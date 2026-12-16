import numpy as np

from pymodaq_utils.utils import ThreadCommand
from pymodaq_data.data import DataToExport, Axis
from pymodaq_gui.parameter import Parameter

from pymodaq.control_modules.viewer_utility_classes import DAQ_Viewer_base, comon_parameters, main
from pymodaq.utils.data import DataFromPlugins

#  TODO:

# on cherche à 
from pymodaq_plugins_workshop.hardware.vs400_mine import VS400Mine 
from pymodaq_plugins_workshop.hardware.link import LidylLink
# TODO:
# (1) change the name of the following class to DAQ_1DViewer_TheNameOfYourChoice
# (2) change the name of this file to daq_1Dviewer_TheNameOfYourChoice ("TheNameOfYourChoice" should be the SAME
#     for the class name and the file name.)
# (3) this file should then be put into the right folder, namely IN THE FOLDER OF THE PLUGIN YOU ARE DEVELOPING:
#     pymodaq_plugins_my_plugin/daq_viewer_plugins/plugins_1D

def parse_frame(payload: bytes):
        """Decode one VS-400 frame (manual chapter 6, frame format). All fields are little-endian.

         Returns (data, info): data is a float array of shape (channels, pixels);
         info is a dict with keys 'frame_no', 'int_ms', 'averages' and 'flags'.
         Raise ValueError if the magic or the CRC32 is wrong.
        """
      # TODO: 1. split the last 4 bytes (CRC32 of everything before) and check them with zlib.crc32
      # TODO: 2. unpack the 24-byte header with struct (magic, version, channels, pixels, frame_no, int_ms, averages, flags)
     # TODO: 3. read channels*pixels uint16 values after the header (np.frombuffer, dtype "<u2") and reshape
        #on commence par splitter les données
        split_data=payload[:-4]
        crc_data=payload[-4:]
        import zlib
        crc_calculated=zlib.crc32(split_data)
        crc_received=int.from_bytes(crc_data, byteorder='little')
        if crc_calculated!=crc_received:
            raise ValueError(f"CRC32 mismatch: calculated {crc_calculated}, received {crc_received}")
        import struct
        header=split_data[:24]
        magic, version, channels, pixels, frame_no, int_ms, averages, flags=struct.unpack("<4sBHHIHHH", header)
        if magic!=b'VS40':
            raise ValueError(f"Magic mismatch: expected b'VS40', got {magic}")
        data=split_data[24:]
        data_array=np.frombuffer(data, dtype="<u2").reshape((channels, pixels))
        info={'frame_no': frame_no, 'int_ms': int_ms, 'averages': averages, 'flags': flags}
        return data_array, info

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
   
        {'title': 'Integration Time:', 'name': 'int_time', 'type': 'float', 'value': 10, 'unit': 'ms', 'min': 1, 'max': 1000},
        {'title': 'Moyenne', 'name': 'average', 'type': 'int', 'value': 1, 'min': 1, 'max': 500},
        {'title': 'Mode acquisition', 'name': 'acq_mode', 'type': 'list', 'value': 'single', 'limits': ['single', 'paired']},
    ]

    def ini_attributes(self):
        #  TODO declare the type of the wrapper (and assign it to self.controller) you're going to use for easy
        #  autocompletion
        self.controller: VS400Mine = None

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

          # TODO when writing your own plugin remove this line and modify the one below
        if self.is_master:
            self.controller = VS400Mine(host=self.settings.child('host').value(), port=self.settings.child('port').value())  #instantiate you driver with whatever arguments are needed
            self.controller.open_communication() # call eventual methods
            
            initialized = self.controller.identify_bool()  # TODO
        else:
            self.controller = controller
            initialized = True

        ## TODO for your custom plugin
        
       
        

        info = "Initialization done avec le spectromètre VS400Mine"
        return info, initialized

    def close(self):
        """Terminate the communication protocol"""
        ## TODO for your custom plugin
        

        # only the master owns the controller (a slave must not close the shared one) and ini_stage/ini_detector may
        # have failed before creating it, so close can be called while self.controller is still None
        if self.is_master and self.controller is not None:
            self.abort_acquisition()  # when writing your own plugin replace this line
            self.controller.close_communication()  # when writing your own plugin replace this line
            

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
        ## TODO for your custom plugin: you should choose EITHER the synchrone or the asynchrone version following
        
        
        data_x_axis = self.controller.calibration()  # if possible
        
        self.x_axis = Axis(data=data_x_axis, label='Wavelength', units='nm', index=0)

        ##synchrone version (blocking function)
        #data_tot = self.controller.acquire_int_avg_raw(integration_time=self.settings.child('int_time').value(), averages=self.settings.child('average').value())  # TODO: replace with your own method to acquire data
        data_tot = self.controller.snap_raw()  # TODO: replace with your own method to acquire data

        self.dte_signal.emit(DataToExport('pymodaq_plugins_workshop',
                                          data=[DataFromPlugins(name='spectrum', data=data_tot,
                                                                dim='Data1D', labels=['Intensity'], units='a.u',
                                                                axes=[self.x_axis])]))

        ##asynchrone version (non-blocking function with callback)
        self.controller.snap_raw(self.callback)
        #########################################################

    def callback(self):
        """optional asynchrone method called when the detector has finished its acquisition of data"""
        data_tot = self.controller.acquire_raw()
        self.dte_signal.emit(DataToExport('pymodaq_plugins_workshop',
                                          data=[DataFromPlugins(name='spectrum', data=data_tot,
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
        #return ''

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
        pass


if __name__ == '__main__':
    main(__file__)
