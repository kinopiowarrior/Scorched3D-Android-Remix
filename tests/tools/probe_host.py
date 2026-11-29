#!/usr/bin/env python3
"""Asks a hosted "Play with Friends" game the way other phones do: is it
listed (the "status" question on the game port + 1) and may one connect
(the game port)?  Once over the loopback address - this phone itself, which
is also where the Bluetooth bridge connects from - and once over the
machine's own network address, which is how a phone on the Wi-Fi looks to
the game.

  probe_host.py <network address of this machine> [port] [seconds to wait]

Prints one line for each of the four and exits with 0 when the game was
reached over loopback at all."""
import socket
import sys
import time


def listed(ip, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(1.5)
    try:
        s.sendto(b"status\0", (ip, port + 1))
        data, _ = s.recvfrom(4096)
        return data.startswith(b"<status ")
    except (socket.timeout, OSError):
        return False
    finally:
        s.close()


def connects(ip, port):
    s = socket.socket()
    s.settimeout(3)
    try:
        s.connect((ip, port))
    except OSError as e:
        return "no connection (%s)" % e
    s.settimeout(2.5)
    try:
        return "refused: closed by the game" if s.recv(64) == b"" else "accepted"
    except socket.timeout:
        return "accepted"
    except OSError:
        return "refused: closed by the game"
    finally:
        s.close()


def main():
    lan = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 27270
    wait = float(sys.argv[3]) if len(sys.argv) > 3 else 120
    end = time.time() + wait
    while time.time() < end and not listed("127.0.0.1", port):
        time.sleep(1)
    up = listed("127.0.0.1", port)
    print("this phone (127.0.0.1): listed %s, connecting: %s" % (up, connects("127.0.0.1", port) if up else "-"))
    print("the Wi-Fi (%s): listed %s, connecting: %s" % (lan, listed(lan, port), connects(lan, port) if up else "-"))
    return 0 if up else 1


if __name__ == "__main__":
    sys.exit(main())
