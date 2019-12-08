from Crypto.Cipher import AES, PKCS1_v1_5
from Crypto.PublicKey import RSA
from Crypto.Hash import SHA
from Crypto import Random
import base64


class Encrypter:
    def __init__(self, rsa_key_file):
        self.aes_encoder, self.aes_key, self.iv = self.create_aes_encoder()
        self.rsa_encoder, self.rsa_key = self.create_rsa_encoder(rsa_key_file)
        self.aes_key_rsa_encrypted = self.encrypt_aes_by_rsa()

    def generate_key(self):
        rndfile = Random.new()
        return rndfile.read(16)

    def create_aes_encoder(self):
        aes_key = self.generate_key()
        iv = Random.new().read(AES.block_size)
        aes_encoder = AES.new(aes_key, AES.MODE_CBC, iv)
        return aes_encoder, aes_key, iv

    def create_rsa_encoder(self, rsa_key_file):
        rsa_key = RSA.importKey(open(rsa_key_file).read())
        rsa_encoder = PKCS1_v1_5.new(rsa_key)
        return rsa_encoder, rsa_key

    def encrypt_aes_by_rsa(self):
        message = self.aes_key
        h = SHA.new(message)
        return self.rsa_encoder.encrypt(message+h.digest())

    def encrypt_image(self, image):
        message = image.tobytes()
        length = 16 - (len(message) % 16)
        message += bytes([length])*length
        return base64.b64encode(self.iv + self.aes_encoder.encrypt(message))
