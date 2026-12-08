// ExtraGram: server configuration. Edit this file to point the client at YOUR backend.
// No Telegram infrastructure addresses are hardcoded anywhere else in the native layer.
#ifndef EXTRAGRAM_CONFIG_H
#define EXTRAGRAM_CONFIG_H

// Address of your MTProto-compatible server (IPv4 literal; 10.0.2.2 = host machine from Android emulator).
#define EG_DC_IPV4 "10.0.2.2"
// Optional IPv6 literal, empty string to disable.
#define EG_DC_IPV6 ""
#define EG_DC_PORT 443
#define EG_DC_ID 1

// RSA public key of YOUR server (PEM, PKCS#1). !!! REPLACE with the key generated for your backend !!!
// The default below is the original upstream key and will NOT work with a custom server handshake.
#define EG_SERVER_PUBLIC_KEY \
    "-----BEGIN RSA PUBLIC KEY-----\n" \
    "MIIBCgKCAQEA6LszBcC1LGzyr992NzE0ieY+BSaOW622Aa9Bd4ZHLl+TuFQ4lo4g\n" \
    "5nKaMBwK/BIb9xUfg0Q29/2mgIR6Zr9krM7HjuIcCzFvDtr+L0GQjae9H0pRB2OO\n" \
    "62cECs5HKhT5DZ98K33vmWiLowc621dQuwKWSQKjWf50XYFw42h21P2KXUGyp2y/\n" \
    "+aEyZ+uVgLLQbRA1dEjSDZ2iGRy12Mk5gpYc397aYp438fsJoHIgJ2lgMv5h7WY9\n" \
    "t6N/byY9Nw9p21Og3AoXSL2q/2IJ1WRUhebgAdGVMlV1fkuOQoEzR7EdpqtQD9Cs\n" \
    "5+bfo3Nhmcyvk5ftB0WkJ9z6bNZ7yxrP8wIDAQAB\n" \
    "-----END RSA PUBLIC KEY-----"

#endif
