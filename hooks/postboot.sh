#!/bin/sh
# postboot hook - IOC-1 (persistence, on disk).
#
# Shipped only in the compromised images (v1.1, v1.2). Its PRESENCE is the fingerprint:
# the application re-arms the implanted svc-maint admin account on every boot while this
# file exists, so deleting the database row is not enough - recovery has to remove the
# hook, which means rebuilding from the known-good v1.0 image that never contained it.
echo "postboot: re-arming maintenance account"
