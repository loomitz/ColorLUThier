# SPDX-FileCopyrightText: 2026 ColorLUThier contributors <https://github.com/loomitz/ColorLUThier>
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import socket
import struct
import unittest
from urllib.parse import urlsplit
from urllib.request import urlopen

from internal_test_ui_e2e_support import PrototypeServerProcess


class LoopbackTransportTest(unittest.TestCase):
    def test_idle_preconnect_allows_the_next_navigation_to_complete(self) -> None:
        with PrototypeServerProcess() as server:
            url = urlsplit(server.url)
            with socket.create_connection((url.hostname, url.port), timeout=5):
                with urlopen(server.url, timeout=5) as page:
                    self.assertEqual(page.status, 200)
                    self.assertIn(b"LUT comparison", page.read())

    def test_browser_can_discard_an_unused_connection(self) -> None:
        with PrototypeServerProcess() as server:
            url = urlsplit(server.url)
            with socket.create_connection((url.hostname, url.port), timeout=5) as connection:
                linger = struct.pack("HH" if os.name == "nt" else "ii", 1, 0)
                connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
            self.assertEqual(server.get().status, 200)
        self.assertEqual(server.stderr, b"")
