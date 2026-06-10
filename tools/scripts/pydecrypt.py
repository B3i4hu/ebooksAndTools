import zlib
import tinyaes
import importlib.util
import sys
import os
from datetime import datetime

CRYPT_BLOCK_SIZE = 16
def decrypt_file(file:str, key:bytes):
    if os.path.isfile(file) and file.endswith(".encrypted"):
        inf = open(file, 'rb')
        iv = inf.read(CRYPT_BLOCK_SIZE)
        # Read the IV from the file
        cipher = tinyaes.AES(key, iv)
        # deccrypt the file
        plaintext = zlib.decompress(cipher.CTR_xcrypt_buffer(inf.read()))
        outf = open(file.replace(".encrypted", ""), 'wb')
        # fix the magic number and timestamp and write the magic number and timestamp
        outf.write(importlib.util.MAGIC_NUMBER + (b'\x00' * 4) + int(datetime.now().timestamp()).to_bytes(4, 'little') + (b'\x00' *4) + plaintext)
        outf.close()
        print("[+] Decrypted file:", file)
    elif os.path.isdir(file):
        for i in os.listdir(file):
            decrypt_file(os.path.join(file, i), key)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"Usage: python {sys.argv[0]} <path> <key>")
        exit(1)
    decrypt_file(sys.argv[1], sys.argv[2].encode('utf-8'))
