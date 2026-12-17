// ExtraGram: server configuration (gramsrv). Edit this file to point the client at YOUR backend.
#ifndef EXTRAGRAM_CONFIG_H
#define EXTRAGRAM_CONFIG_H

// Address of your MTProto server.
#define EG_DC_IPV4 "31.77.145.213"
#define EG_DC_IPV6 ""
#define EG_DC_PORT 2398
// gramsrv serves datacenter id 2 (see "dc" in its startup log / server-info).
#define EG_DC_ID 2

// Public RSA key of YOUR server (PKCS#1), from http://<host>:2398/owpengram/server-info
#define EG_SERVER_PUBLIC_KEY \
    "-----BEGIN RSA PUBLIC KEY-----\n" \
    "MIIBCgKCAQEAxF//0M0+/5PzgdNagTX+J+dJgr75ZCTuiG8i4x7YwmJF+jiOGCjm\n" \
    "7X7BLCaMc1+hOZYDL3+Gvle/AKykW1qouaCJMVx/H+2l8LFXLelZ2PLawTb8A7Bl\n" \
    "TqWzL3db5BugMNWziL9TuhR8In1bwKY07QVpR9in5zjAsAGLBk+mGt0DnVyMf1Xo\n" \
    "p2lLCFNmm0F4ykcAeaLCCIPbGWddliLY8xEEhI4GO2l1U3kZMwIOdOnAGJFtgUAo\n" \
    "Te+FHR6F1s9adCVZB1teL/hf9R+WmekJwygVz0MYEH7y6U49T45+/W7OF6X6g0W0\n" \
    "j1uSSrsY4qN7twxbTad9zdGZ7ys+9v+PuQIDAQAB\n" \
    "-----END RSA PUBLIC KEY-----\n"

// Fingerprint of the key above (low 64 bits of SHA1(n,e)); matches "rsa_fingerprint" in the server log.
#define EG_SERVER_KEY_FINGERPRINT 11366621793168047871ULL

#endif
