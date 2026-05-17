# =============================================================
# crypto_utils.py
# Shared utility functions for encryption, decryption, and hashing.
# Both sender and receiver will import from this file.
# =============================================================

import hashlib       # Built-in: for SHA-256 hashing
import os            # Built-in: for generating random bytes
import struct        # Built-in: for packing numbers into bytes

from Crypto.Cipher import AES        # AES encryption (from pycryptodome)
from Crypto.PublicKey import RSA     # RSA key generation
from Crypto.Cipher import PKCS1_OAEP # RSA encryption padding scheme
from Crypto.Util.Padding import pad, unpad  # For AES block padding


# ---------------------------------------------------------------
# HASHING
# ---------------------------------------------------------------

def compute_sha256(filepath):
    """
    Reads a file and computes its SHA-256 hash (a unique fingerprint).
    This is used BEFORE encryption so the receiver can verify the file
    was not tampered with.

    Returns: A hex string like "a3f2c1..." representing the hash.
    Raises: FileNotFoundError if the file does not exist.
            ValueError if the filepath is empty.
    """
    # Validation: check that filepath is not empty
    if not filepath or not filepath.strip():
        raise ValueError("Filepath cannot be empty.")

    # Validation: check the file actually exists
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    sha256 = hashlib.sha256()

    # Read the file in chunks to handle large files without running out of memory
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):  # Read 64KB at a time
            sha256.update(chunk)

    return sha256.hexdigest()  # Returns a 64-character hex string


def verify_sha256(data_bytes, expected_hash):
    """
    Verifies that a block of raw bytes matches an expected SHA-256 hash.
    Used on the receiver side after decryption.

    Returns: True if the hash matches, False if the file was tampered with.
    Raises: ValueError if inputs are invalid.
    """
    # Validation: data must not be empty
    if not data_bytes:
        raise ValueError("Data bytes cannot be empty for hash verification.")

    # Validation: expected hash must be a 64-character hex string
    if not expected_hash or len(expected_hash) != 64:
        raise ValueError("Expected hash must be a valid 64-character SHA-256 hex string.")

    computed = hashlib.sha256(data_bytes).hexdigest()
    return computed == expected_hash


# ---------------------------------------------------------------
# AES ENCRYPTION / DECRYPTION
# ---------------------------------------------------------------

def aes_encrypt(data_bytes, aes_key):
    """
    Encrypts raw bytes using AES in CBC mode.

    AES needs:
    - A key (16, 24, or 32 bytes long) — we use 32 bytes (AES-256)
    - An IV (Initialization Vector) — a random 16-byte value added for security
    - Data padded to a multiple of 16 bytes

    Returns: (iv, ciphertext) — both are needed to decrypt later.
    Raises: ValueError for invalid inputs.
    """
    # Validation: key must be exactly 32 bytes for AES-256
    if not aes_key or len(aes_key) != 32:
        raise ValueError("AES key must be exactly 32 bytes (AES-256).")

    # Validation: data must not be empty
    if not data_bytes:
        raise ValueError("Cannot encrypt empty data.")

    iv = os.urandom(16)  # Generate a random 16-byte IV
    cipher = AES.new(aes_key, AES.MODE_CBC, iv)

    # Pad data to be a multiple of 16 bytes (AES block size requirement)
    padded_data = pad(data_bytes, AES.block_size)
    ciphertext = cipher.encrypt(padded_data)

    return iv, ciphertext


def aes_decrypt(iv, ciphertext, aes_key):
    """
    Decrypts AES-encrypted bytes back to the original data.

    Returns: The original plaintext bytes.
    Raises: ValueError for invalid inputs or decryption failure.
    """
    # Validation: IV must be exactly 16 bytes
    if not iv or len(iv) != 16:
        raise ValueError("IV must be exactly 16 bytes.")

    # Validation: key must be exactly 32 bytes
    if not aes_key or len(aes_key) != 32:
        raise ValueError("AES key must be exactly 32 bytes (AES-256).")

    # Validation: ciphertext must not be empty
    if not ciphertext:
        raise ValueError("Ciphertext cannot be empty.")

    try:
        cipher = AES.new(aes_key, AES.MODE_CBC, iv)
        padded_plaintext = cipher.decrypt(ciphertext)
        plaintext = unpad(padded_plaintext, AES.block_size)  # Remove padding
        return plaintext
    except (ValueError, KeyError) as e:
        raise ValueError(f"Decryption failed. Data may be corrupted or key is wrong. Details: {e}")


# ---------------------------------------------------------------
# RSA KEY GENERATION AND KEY EXCHANGE
# ---------------------------------------------------------------

def generate_rsa_keypair():
    """
    Generates an RSA public/private key pair (2048-bit).

    The PUBLIC key is shared with the other PC so they can encrypt the AES key.
    The PRIVATE key stays secret and is used to decrypt the AES key.

    Returns: (private_key, public_key) as RSA key objects.
    """
    key = RSA.generate(2048)  # 2048-bit RSA key — secure enough for local use
    private_key = key
    public_key = key.publickey()
    return private_key, public_key


def rsa_encrypt_key(aes_key, public_key):
    """
    Encrypts the AES key using an RSA public key.
    This is how we safely share the AES key over the network — only the
    holder of the matching private key can decrypt it.

    Returns: Encrypted AES key as bytes.
    Raises: ValueError for invalid inputs.
    """
    # Validation: AES key must be 32 bytes
    if not aes_key or len(aes_key) != 32:
        raise ValueError("AES key must be exactly 32 bytes.")

    # Validation: public key must be an RSA key object
    if public_key is None:
        raise ValueError("Public key cannot be None.")

    cipher_rsa = PKCS1_OAEP.new(public_key)
    encrypted_key = cipher_rsa.encrypt(aes_key)
    return encrypted_key


def rsa_decrypt_key(encrypted_aes_key, private_key):
    """
    Decrypts the AES key using an RSA private key.

    Returns: The original 32-byte AES key.
    Raises: ValueError for invalid inputs or decryption failure.
    """
    # Validation: encrypted key must not be empty
    if not encrypted_aes_key:
        raise ValueError("Encrypted AES key cannot be empty.")

    # Validation: private key must not be None
    if private_key is None:
        raise ValueError("Private key cannot be None.")

    try:
        cipher_rsa = PKCS1_OAEP.new(private_key)
        aes_key = cipher_rsa.decrypt(encrypted_aes_key)
        return aes_key
    except (ValueError, TypeError) as e:
        raise ValueError(f"RSA decryption failed. Wrong private key or corrupted data. Details: {e}")


def export_public_key(public_key):
    """
    Exports an RSA public key to bytes so it can be sent over the network.
    Returns: PEM-encoded bytes.
    """
    if public_key is None:
        raise ValueError("Public key cannot be None.")
    return public_key.export_key("PEM")


def import_public_key(pem_bytes):
    """
    Imports an RSA public key from PEM bytes received over the network.
    Returns: RSA key object.
    Raises: ValueError if the bytes are not a valid RSA public key.
    """
    if not pem_bytes:
        raise ValueError("PEM bytes cannot be empty.")
    try:
        return RSA.import_key(pem_bytes)
    except (ValueError, IndexError, TypeError) as e:
        raise ValueError(f"Failed to import public key. Invalid PEM data. Details: {e}")


# ---------------------------------------------------------------
# NETWORK HELPERS
# ---------------------------------------------------------------

def send_with_length(sock, data, progress_callback=None):
    """
    Sends data prefixed with its length (4-byte header).
    The receiver uses the length header to know exactly how many bytes to read.
    If progress_callback is provided, it sends the data in chunks and calls
    progress_callback(bytes_sent, total_bytes).
    """
    if data is None:
        raise ValueError("Cannot send None data.")
    length = len(data)
    # Send the 4-byte header
    sock.sendall(struct.pack(">I", length))
    
    # Send the data
    if progress_callback:
        chunk_size = 65536  # 64KB chunks
        sent = 0
        while sent < length:
            chunk = data[sent:sent+chunk_size]
            sock.sendall(chunk)
            sent += len(chunk)
            progress_callback(sent, length)
    else:
        sock.sendall(data)