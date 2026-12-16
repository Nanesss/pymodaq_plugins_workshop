import numpy as np

from pymodaq_utils.utils import ThreadCommand
from pymodaq_data.data import DataToExport, Axis, DataRaw
from pymodaq_gui.parameter import Parameter

from pymodaq.control_modules.viewer_utility_classes import DAQ_Viewer_base, comon_parameters, main
from pymodaq.utils.data import DataFromPlugins

#  TODO:

# on cherche à 
from pymodaq_plugins_workshop.hardware.vs400_mine import VS400Mine 
from pymodaq_plugins_workshop.hardware.link import LidylLink
from pymodaq_plugins_workshop.hardware.ps10_mine import PS10Mine
# TODO:
# (1) change the name of the following class to DAQ_1DViewer_TheNameOfYourChoice
# (2) change the name of this file to daq_1Dviewer_TheNameOfYourChoice ("TheNameOfYourChoice" should be the SAME
#     for the class name and the file name.)
# (3) this file should then be put into the right folder, namely IN THE FOLDER OF THE PLUGIN YOU ARE DEVELOPING:
#     pymodaq_plugins_my_plugin/daq_viewer_plugins/plugins_1D

import struct
import zlib
import numpy as np


def parse_frame(payload: bytes):
    """Decode one VS-400 frame (Table 5, little-endian).

    Returns (data, info): data is a float array of shape (channels, pixels);
    info is a dict with keys 'frame_no', 'int_ms', 'averages' and 'flags'.
    Raise ValueError if the magic or the CRC32 is wrong.
    """
    header_fmt = "<4sHHIIfHH"
    header_size = struct.calcsize(header_fmt)  # 24 bytes

    if not isinstance(payload, (bytes, bytearray)) or len(payload) < header_size + 4:
        raise ValueError(f"Payload too short: got {len(payload) if hasattr(payload, '__len__') else 'non-bytes'}")

    # 1. Split last 4 bytes (CRC32) and verify against everything before
    body = payload[:-4]
    crc_received = int.from_bytes(payload[-4:], byteorder="little", signed=False)
    crc_calculated = zlib.crc32(body) & 0xFFFFFFFF
    if crc_calculated != crc_received:
        raise ValueError(
            f"CRC32 mismatch: calculated {crc_calculated:#010x}, received {crc_received:#010x}"
        )

    # 2. Unpack 24-byte header
    magic, version, channels, pixels, frame_no, int_ms, averages, flags = struct.unpack(
        header_fmt, body[:header_size]
    )
    if magic != b"VS4F":
        raise ValueError(f"Magic mismatch: expected b'VS4F', got {magic!r}")

    # 3. Read channels * pixels uint16 values after the header and reshape to (channels, pixels)
    raw_pixels = body[header_size:]
    expected_bytes = int(channels) * int(pixels) * 2
    if len(raw_pixels) != expected_bytes:
        raise ValueError(
            f"Pixel data byte count mismatch: expected {expected_bytes} for "
            f"({channels}, {pixels}) uint16, got {len(raw_pixels)}"
        )

    data = (
        np.frombuffer(raw_pixels, dtype="<u2", count=int(channels) * int(pixels))
        .reshape((int(channels), int(pixels)))
        .astype(np.float64)
    )
    info = {
        "version": version,
        "frame_no": frame_no,
        "int_ms": float(int_ms),
        "averages": averages,
        "flags": flags,
    }
    return data, info


class DAQ_1DViewer_spectro(DAQ_Viewer_base):
    """ Instrument plugin class for a 1D viewer.
    
    This object inherits all functionalities to communicate with PyMoDAQ’s DAQ_Viewer module through inheritance via
    DAQ_Viewer_base. It makes a bridge between the DAQ_Viewer module and the Python wrapper of a particular instrument.

    TODO Complete the docstring of your plugin with:
        * The set of instruments that should be compatible with this instrument plugin.
        * With which instrument it has actually been tested.
        * The version of PyMoDAQ during the test.
        * The version of the operating system.
        * Installation instructions: what manufacturer’s drivers should be installed to make it run?

    Attributes:
    -----------
    controller: object
        The particular object that allow the communication with the hardware, in general a python wrapper around the
         hardware library.
         
    # TODO add your particular attributes here if any

    """

    params = comon_parameters + [
        {'title': 'port', 'name': 'port', 'type': 'int', 'value': 5002},
        {'title': 'host', 'name': 'host', 'type': 'str', 'value': '127.0.0.1'},
   
        {'title': 'Integration Time (ms):', 'name': 'int_time', 'type': 'float', 'value': 10, 'min': 1, 'max': 1000},
        {'title': 'Moyenne', 'name': 'average', 'type': 'int', 'value': 1, 'min': 1, 'max': 500},
        {'title': 'Mode acquisition', 'name': 'acq_mode', 'type': 'list', 'value': 'single', 'limits': ['single', 'paired']},
        
        {'title': 'Dark Spectrum', 'name': 'dark_spectrum', 'type': 'list', 'value': 'OFF', 'limits': ['ON', 'OFF']},
        
        {'title': 'port_shutter', 'name': 'port_shutter', 'type': 'int', 'value': 5003},
        {'title': 'host_shutter', 'name': 'host_shutter', 'type': 'str', 'value': '127.0.0.1'},
        
        {'title': 'Shutter', 'name': 'shutter_status', 'type': 'list', 'value': 'OPEN', 'limits': ['OPEN', 'CLOSED']},
        
    ]

    def ini_attributes(self):
        #  TODO declare the type of the wrapper (and assign it to self.controller) you're going to use for easy
        #  autocompletion
        self.controller: VS400Mine = None
        self.shutter: PS10Mine = None

        # TODO declare here attributes you want/need to init with a default value

        #self.set_averages = self.settings.child('average')
        #self.set_integration_ms = self.settings.child('int_time')
        #self.set_mode = self.settings.child('acq_mode')
        


    def ini_detector(self, controller=None):
        """Detector communication initialization

        Parameters
        ----------
        controller: (object)
            custom object of a PyMoDAQ plugin (Slave case). None if only one actuator/detector by controller
            (Master case)

        Returns
        -------
        info: str
        initialized: bool
            False if initialization failed otherwise True
        """

          
        if self.is_master:
            self.controller = VS400Mine(host=self.settings.child('host').value(), port=self.settings.child('port').value())  #instantiate you driver with whatever arguments are needed
            self.controller.open_communication() # call eventual methods

            self.shutter = PS10Mine(host=self.settings.child('host_shutter').value(), port=self.settings.child('port_shutter').value())
            self.shutter.open_communication_shutter()

            
            initialized = self.controller.identify_bool()  # TODO

            self.controller.set_integration_ms(self.settings.child('int_time').value())
            self.controller.set_averages(self.settings.child('average').value())
            self.controller.set_mode(self.settings.child('acq_mode').value())

            
            self.shutter.set_shutter(open_=True)
            

            data_x_axis = self.controller.calibration()  # if possible
                    
            self.x_axis = Axis(data=data_x_axis, label='Wavelength', units='nm', index=0)

           # if self.settings.child('dark_spectrum').value() == 'ON':
            #                self.controller.dark()
             #               self.controller.substract_dark(state='ON')
            self.controller.subtract_dark_plugin(state=self.settings.child('dark_spectrum').value())


            data_bytes_on = self.controller.snap_raw() 

            self.shutter.set_shutter(open_=False)

            data_bytes_off  = self.controller.snap_raw()

            data_tot_on, info_on = parse_frame(data_bytes_on)  

            data_tot_on = data_tot_on[0]  # we take the first channel only for the moment

            data_tot_off, info_off = parse_frame(data_bytes_off)
            data_tot_off = data_tot_off[0]

            eps=1e-10
            denom = np.where(np.abs(data_tot_on) > eps, data_tot_on, np.nan)
            rel_diff = (data_tot_on - data_tot_off) / denom

            data_envoye= [data_tot_on, data_tot_off, rel_diff]

            
            
            self.dte_signal.emit(DataToExport('pymodaq_plugins_workshop',data=[DataRaw(name='Shutter on/off',data=[data_tot_on, data_tot_off], labels=['shutter on', 'shutter off'],axes=[self.x_axis]),
                                                                               DataRaw(name='relat diff', data=[rel_diff], labels=['rel diff'], axes=[self.x_axis])]))
                                                  #    data=[DataFromPlugins(name='spectrum', data=data_envoye,
                                                      #                      dim='Data1D', labels=['shutter on', 'shutter off', 'relative diff'], units='a.u',
                                                         #                   axes=[self.x_axis])]))


        else:
            self.controller = controller
            initialized = True

       
        
       
        

        info = "Initialization done avec le spectromètre VS400Mine"
        return info, initialized

    
        

    def close(self):
        """Terminate the communication protocol"""
        
        

        # only the master owns the controller (a slave must not close the shared one) and ini_stage/ini_detector may
        # have failed before creating it, so close can be called while self.controller is still None
        if self.is_master and self.controller is not None:
            #self.abort_acquisition()  # when writing your own plugin replace this line
            self.controller.close_communication()  # when writing your own plugin replace this line
            self.shutter.close_communication_shutter()
            

    

    def grab_data(self, Naverage=1, **kwargs):
        """Start a grab from the detector

        Parameters
        ----------
        Naverage: int
            Number of hardware averaging (if hardware averaging is possible, self.hardware_averaging should be set to
            True in class preamble and you should code this implementation)
        kwargs: dict
            others optionals arguments
        """
        
        
        

        data_x_axis = self.controller.calibration()  # if possible
        
        self.x_axis = Axis(data=data_x_axis, label='Wavelength', units='nm', index=0)

        self.shutter.set_shutter(open_=True)

        self.controller.subtract_dark_plugin(state=self.settings.child('dark_spectrum').value())
        
        ##synchrone version (blocking function)
        #data_tot = self.controller.acquire_int_avg_raw(integration_time=self.settings.child('int_time').value(), averages=self.settings.child('average').value())  # TODO: replace with your own method to acquire data
        data_bytes_on = self.controller.snap_raw()  
        data_tot_on, info_on = parse_frame(data_bytes_on)

        data_tot_on = data_tot_on[0]  # we take the first channel only for the moment

        self.shutter.set_shutter(open_=False)

        data_bytes_off = self.controller.snap_raw()  
        data_tot_off, info_off = parse_frame(data_bytes_off)
        
        data_tot_off = data_tot_off[0]  # 

        eps=1e-10
        denom = np.where(np.abs(data_tot_on) > eps, data_tot_on, np.nan)
        rel_diff = (data_tot_on - data_tot_off) / denom
        

        data_envoye= [data_tot_on, data_tot_off, rel_diff]

        #self.dte_signal.emit(DataToExport('pymodaq_plugins_workshop',
                            #              data=[DataFromPlugins(name='spectrum', data=data_envoye,
                             #                                   dim='Data1D', labels=['shutter on', 'shutter off', 'relative diff'], units='a.u',
                              #                                  axes=[self.x_axis])]))
        self.dte_signal.emit(DataToExport('pymodaq_plugins_workshop',data=[DataRaw(name='Shutter on/off',data=[data_tot_on, data_tot_off], labels=['shutter on', 'shutter off'],axes=[self.x_axis]),
                                                                                       DataRaw(name='relat diff', data=[rel_diff], labels=['rel diff'], axes=[self.x_axis])]))
        ##asynchrone version (non-blocking function with callback)
        #self.controller.snap_raw(self.callback)
        #########################################################

    def callback(self):
        """optional asynchrone method called when the detector has finished its acquisition of data"""
        data_bytes = self.controller.snap_raw()
        data_tot, info = parse_frame(data_bytes)

        data_tot = data_tot[0]  # we take the first channel only for the moment


        data_envoye= [data_tot]
        self.dte_signal.emit(DataToExport('pymodaq_plugins_workshop',
                                          data=[DataFromPlugins(name='spectrum', data=data_envoye,
                                                                dim='Data1D', labels=['Intensity'], units=['a.u.'],
                                                                axes=[self.x_axis])]))

    def stop(self):
        """Stop the current grab hardware wise if necessary"""
        ## TODO for your custom plugin
        pass
        #raise NotImplementedError  # when writing your own plugin remove this line
        #self.controller.your_method_to_stop_acquisition()  # when writing your own plugin replace this line
        #self.emit_status(ThreadCommand('Update_Status', ['Some info you want to log']))
        ##############################
        self.shutter.set_shutter(open_=False)
        self.controller.clear_dark()  # when writing your own plugin replace this line
        self.controller.abort_acquisition()  # when writing your own plugin replace this line
        self.emit_status(ThreadCommand('Update_Status', ['Acquisition aborted']))

    def commit_settings(self, param: Parameter):
        """Apply the consequences of a change of value in the detector settings

        Parameters
        ----------
        param: Parameter
            A given parameter (within detector_settings) whose value has been changed by the user
        """
        ## TODO for your custom plugin
       # if param.name() == "a_parameter_you've_added_in_self.params":
        #   self.controller.your_method_to_apply_this_param_change()
#        elif ...
        ##
        if param.name() == "int_time":
            self.controller.set_integration_ms(param.value())
        elif param.name() == "average":
            self.controller.set_averages(param.value())
        elif param.name() == "acq_mode":
            self.controller.set_mode(param.value())
        elif param.name() == "dark_spectrum":
            self.controller.subtract_dark_plugin(state=param.value())
        elif param.name() == "shutter_status":
            self.shutter.set_shutter(open_=param.value())



if __name__ == '__main__':
    main(__file__)
