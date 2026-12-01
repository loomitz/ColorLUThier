# SPDX-FileCopyrightText: 2026 ColorLUThier contributors <https://github.com/loomitz/ColorLUThier>
# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise the normal local-path forms and read browser-decoded preview pixels."""

from __future__ import annotations

import os
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.support.ui import WebDriverWait

from internal_test_ui_e2e_support import PrototypeServerProcess


def verify_comparison(browser: webdriver.Chrome, reference: Path) -> None:
    def field(form: str, name: str):
        return browser.find_element(By.CSS_SELECTOR, f'[data-testid="{form}"] [name="{name}"]')

    def submit(form: str) -> None:
        button = browser.find_element(By.CSS_SELECTOR, f'[data-testid="{form}"] button')
        button.click()
        WebDriverWait(browser, 15).until(expected_conditions.staleness_of(button))

    field("reference-path-form", "reference-path").send_keys(str(reference))
    submit("reference-path-form")
    cube = Path(__file__).parent / "fixtures" / "red-blue-swap-2" / "input.cube"
    field("cube-path-form", "cube-path").send_keys(str(cube.resolve()))
    submit("cube-path-form")

    red, blue, purple = [255, 0, 0], [0, 0, 255], [128, 0, 128]
    for mix, bypass, expected in (("1", False, blue), ("0.5", False, purple),
                                  ("0", False, red), ("1", True, red)):
        control = field("comparison-form", "mix")
        control.clear()
        control.send_keys(mix)
        checkbox = field("comparison-form", "bypass")
        if checkbox.is_selected() != bypass:
            checkbox.click()
        submit("comparison-form")
        pixels = browser.execute_async_script("""
            const done = arguments[0];
            const images = Array.from(document.querySelectorAll('.comparison-pair img'));
            Promise.all(images.map(async image => {
                await image.decode();
                const canvas = document.createElement('canvas');
                canvas.width = image.naturalWidth;
                canvas.height = image.naturalHeight;
                const context = canvas.getContext('2d');
                context.drawImage(image, 0, 0);
                return Array.from(context.getImageData(1, 0, 1, 1).data).slice(0, 3);
            })).then(done, () => done('Image decode failed'));
        """)
        if pixels != [red, expected]:
            raise AssertionError(f"Mix {mix}, bypass {bypass}: expected {[red, expected]}, got {pixels}")
        print(f"Mix {mix}, bypass {bypass}: original/result RGB {pixels}", flush=True)


def main() -> None:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    driver_dir = os.environ.get("CHROMEWEBDRIVER")
    executable = "chromedriver.exe" if os.name == "nt" else "chromedriver"
    service = Service(str(Path(driver_dir) / executable)) if driver_dir else Service()
    with TemporaryDirectory() as directory, PrototypeServerProcess() as app:
        reference = Path(directory) / "patches.ppm"
        reference.write_bytes(b"P6\n2 2\n255\n" + bytes.fromhex("000000 ff0000 00ff00 0000ff"))
        with webdriver.Chrome(options=options, service=service) as browser:
            browser.set_page_load_timeout(30)
            print(platform.system(), "Chrome", browser.capabilities["browserVersion"], flush=True)
            browser.get(app.url)
            verify_comparison(browser, reference)


if __name__ == "__main__":
    main()
