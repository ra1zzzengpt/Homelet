"""Check a TCP endpoint and read its SSH identification without logging in."""
import socket
import time


def check(host, port, timeout=4):
    started = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            elapsed = (time.monotonic() - started) * 1000
            sock.settimeout(timeout)
            data = b''
            while len(data) < 4096:
                chunk = sock.recv(min(512, 4096 - len(data)))
                if not chunk:
                    break
                data += chunk
                for line in data.split(b'\n')[:-1]:
                    line = line.rstrip(b'\r')
                    if line.startswith(b'SSH-'):
                        banner = line.decode('ascii', errors='replace')[:120]
                        return f'Status: SSH responding\nTCP connect: {elapsed:.0f} ms\n{banner}'
            return f'Status: TCP open; SSH banner not received\nTCP connect: {elapsed:.0f} ms'
    except (TimeoutError, ConnectionRefusedError, OSError) as error:
        if isinstance(error, TimeoutError):
            reason = 'Connection timed out'
        elif isinstance(error, ConnectionRefusedError):
            reason = 'Connection refused'
        else:
            reason = str(error)
        if 'elapsed' in locals():
            return f'Status: TCP open; SSH banner unavailable\nTCP connect: {elapsed:.0f} ms\n{reason}'
        return f'Status: unreachable\n{reason}'
