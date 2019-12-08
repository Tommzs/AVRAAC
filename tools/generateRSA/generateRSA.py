from Crypto.PublicKey import RSA

key = RSA.generate(2048)
privatekey = key.exportKey()
publickey = key.publickey().exportKey("PEM")
open('private_key.pem', 'wb').write(privatekey)
open('public_key.pem', 'wb').write(publickey)
