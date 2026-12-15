# On cherche à tester la connexion série avec un périphérique simulé. Pour ce faire, nous allons utiliser la bibliothèque `pyserial` pour établir une connexion série et envoyer des commandes à un périphérique fictif.

#on commence par le spectromètre qui présente comme port 5002
# nom pour lidyl-term VS400

#127.0.0.1:5002 port série simulé pour le spectromètre


from src.pymodaq_plugins_workshop.hardware.vs400_mine import VS400Mine

from src.pymodaq_plugins_workshop.hardware.link import LidylLink



spectrometer = VS400Mine(host="127.0.0.1", port=5002) 
spectrometer.open()
identifiant=spectrometer.query("*IDN?")  # On envoie la commande *IDN? pour obtenir l'identifiant du spectromètre
print(f"Identifiant du spectromètre : {identifiant}")
