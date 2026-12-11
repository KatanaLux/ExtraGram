// ExtraGram: server configuration. Edit this file to point the client at YOUR backend.
// No Telegram infrastructure addresses are hardcoded anywhere else in the native layer.
#ifndef EXTRAGRAM_CONFIG_H
#define EXTRAGRAM_CONFIG_H

// Address of your MTProto-compatible server (Teamgram gateway).
#define EG_DC_IPV4 "31.77.145.213"
#define EG_DC_IPV6 ""
#define EG_DC_PORT 10443
#define EG_DC_ID 1

// Public RSA key of the server (PKCS#1). NOTE: this is Teamgram's DEFAULT key shipped in its public repo;
// replace it with your own generated key pair before any real use.
#define EG_SERVER_PUBLIC_KEY \
    "-----BEGIN RSA PUBLIC KEY-----\n" \
    "MIIBCgKCAQEAvKLEOWTzt9Hn3/9Kdp/RdHcEhzmd8xXeLSpHIIzaXTLJDw8BhJy1\n" \
    "jR/iqeG8Je5yrtVabqMSkA6ltIpgylH///FojMsX1BHu4EPYOXQgB0qOi6kr08iX\n" \
    "ZIH9/iOPQOWDsL+Lt8gDG0xBy+sPe/2ZHdzKMjX6O9B4sOsxjFrk5qDoWDrioJor\n" \
    "AJ7eFAfPpOBf2w73ohXudSrJE0lbQ8pCWNpMY8cB9i8r+WBitcvouLDAvmtnTX7a\n" \
    "khoDzmKgpJBYliAY4qA73v7u5UIepE8QgV0jCOhxJCPubP8dg+/PlLLVKyxU5Cdi\n" \
    "QtZj2EMy4s9xlNKzX8XezE0MHEa6bQpnFwIDAQAB\n" \
    "-----END RSA PUBLIC KEY-----\n"

// Fingerprint of the key above (low 64 bits of SHA1(n,e)), must equal KeyFingerprint in the server config.
#define EG_SERVER_KEY_FINGERPRINT 12240908862933197005ULL

#endif
