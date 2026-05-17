# Secure File Transfer System
**AES-256 Encryption + RSA Key Exchange + SHA-256 Integrity Verification**

---

## 📁 Files
| File | Purpose |
|---|---|
| `crypto_utils.py` | Shared encryption, decryption, and hashing functions |
| `sender.py` | Core send logic (no GUI) |
| `receiver.py` | Core receive logic (no GUI) |
| `ui_sender.py` | Sender with GUI — run on PC 1 |
| `ui_receiver.py` | Receiver with GUI — run on PC 2 |

---

## ⚙️ Setup (do this on BOTH PCs)

### 1. Install Python
Download from https://python.org — check ✅ "Add Python to PATH"

### 2. Install the only required library
```bash
pip install pycryptodome
```

### 3. Put all 5 files in the same folder on both PCs

---

## 🚀 How to Run

### On PC 2 (Receiver) — start FIRST
```bash
python ui_receiver.py
```
Click **"Start Listening"**. Find your IP with:
- Windows: `ipconfig` → look for IPv4 Address
- Linux/Mac: `hostname -I`

### On PC 1 (Sender) — start SECOND
```bash
python ui_sender.py
```
1. Enter the Receiver's IP address
2. Click **"Browse"** to choose a file
3. Click **"Send File Securely"**

---

## 🔐 How It Works

```
PC 1 (Sender)                          PC 2 (Receiver)
─────────────────                      ─────────────────────
1. Select file
2. SHA-256 hash file      ←── RSA public key ───
3. Generate AES-256 key   ──── encrypted AES key ──→
4. AES encrypt file       ──── IV + hash + file ───→   5. Decrypt AES key
                                                        6. AES decrypt file
                                                        7. Verify SHA-256 ✅
                                                        8. Save file
```

---

## ✅ Validations Included

### crypto_utils.py
- AES key must be exactly 32 bytes
- IV must be exactly 16 bytes
- SHA-256 hash must be 64 hex characters
- RSA keys cannot be None

### sender.py
- File must exist and not be empty
- IP address must be set (not the placeholder)
- Port must be 1–65535

### receiver.py
- Filename safety check (prevents path traversal attacks)
- Received hash must be valid 64-char hex
- Data size limit: 500 MB
- Port must be valid

### ui_sender.py
- IP address format validation (four 0–255 numbers)
- Port range check
- File must be selected and exist

### ui_receiver.py
- Port range check
- Save directory cannot be empty

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `Connection refused` | Make sure receiver is running first |
| `pip install fails` | Run terminal as administrator |
| `ModuleNotFoundError: Crypto` | Run `pip install pycryptodome` (not `pycrypto`) |
| Can't connect between PCs | Check firewall — allow Python on port 5001 |
| `File not found` | Use the full path or Browse button |
