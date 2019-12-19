from Crypto.Cipher import AES, PKCS1_v1_5
from Crypto.PublicKey import RSA
from Crypto.Hash import SHA
from Crypto import Random
from base64 import b64encode
import json


class Encrypter:
    def __init__(self, rsa_key_file):
        self.aes_key = self.generate_key()
        self.rsa_encoder, self.rsa_key = self.create_rsa_encoder(rsa_key_file)
        self.aes_key_rsa_encrypted = self.encrypt_aes_by_rsa()

    def generate_key(self):
        rndfile = Random.new()
        return rndfile.read(16)

    def create_rsa_encoder(self, rsa_key_file):
        rsa_key = RSA.importKey(open(rsa_key_file).read())
        rsa_encoder = PKCS1_v1_5.new(rsa_key)
        return rsa_encoder, rsa_key

    def encrypt_aes_by_rsa(self):
        message = self.aes_key
        h = SHA.new(message)
        return self.rsa_encoder.encrypt(message+h.digest())

    def encrypt_data(self, data):
        message = data.tobytes()
        length = 16 - (len(message) % 16)
        message += bytes([length])*length
        aes_encoder = AES.new(self.aes_key, AES.MODE_EAX)
        encrypted_message, tag = aes_encoder.encrypt_and_digest(message)
        json_k = ['nonce', 'ciphertext', 'tag']
        json_v = [b64encode(x).decode('utf-8') for x in [aes_encoder.nonce, encrypted_message, tag]]
        return dict(zip(json_k, json_v))
