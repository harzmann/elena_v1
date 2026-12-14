"""Regression: use esptool's real image rewrite, without opening a device."""
import contextlib,io,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from esptool.bin_image import ESP32S3FirmwareImage,ImageSegment
from esptool.cmds import _update_image_flash_params
from esptool.targets.esp32s3 import ESP32S3ROM
from notruf_simulator import flash

class FlashBootTests(unittest.TestCase):
    def test_s3_rom_header_stays_dio_for_all_three_roles(self):
        rom=object.__new__(ESP32S3ROM)
        for role,size in [('zentrale','16MB'),('fahrkorb','8MB'),('maschinenraum','8MB')]:
            with self.subTest(role=role),tempfile.TemporaryDirectory() as td:
                path=Path(td)/'bootloader.bin'
                image=ESP32S3FirmwareImage();image.flash_mode=2
                image.flash_size_freq=rom.parse_flash_size_arg(size)|rom.parse_flash_freq_arg('80m')
                image.entrypoint=0x40378000;segment=ImageSegment(0x3fce2820,bytes(range(32)));segment.name='.dram0.data';image.segments=[segment];image.save(str(path))
                original=path.read_bytes()
                with mock.patch.object(flash,'images',return_value=[path,Path('parts'),Path('app')]),mock.patch('esptool.main') as run:
                    flash.program('COM_TEST',role,lambda line:None)
                args=run.call_args.args[0]
                settings=SimpleNamespace(chip='esp32s3',flash_mode=args[args.index('--flash_mode')+1],flash_freq=args[args.index('--flash_freq')+1],flash_size=args[args.index('--flash_size')+1])
                with contextlib.redirect_stdout(io.StringIO()):
                    transmitted=_update_image_flash_params(rom,0,settings,original)
                    settings.flash_mode='qio';broken=_update_image_flash_params(rom,0,settings,original)
                self.assertEqual(transmitted,original,'Flashing must preserve the valid ROM boot image')
                self.assertEqual(transmitted[2],2)
                self.assertEqual(broken[2],0)
                self.assertNotEqual(broken,original,'Regression must detect the original failing rewrite')
                self.assertNotIn('erase_flash',args)

if __name__=='__main__':unittest.main()
