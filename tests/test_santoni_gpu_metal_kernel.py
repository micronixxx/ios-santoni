"""Host ASan/UBSan contracts for ugg Metal kernel support (multiclient + A505 compute)."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.reconstruct_santoni_touch import reconstruct

FILES = (
    'bsd/dev/santoni_gpu_core.h', 'bsd/dev/santoni_gpu_uapi.h',
    'bsd/dev/santoni_gpu_graphics.h', 'bsd/dev/santoni_gpu_graphics.c',
    'bsd/dev/santoni_gpu_graphics_uapi.h',
    'bsd/dev/santoni_gpu_pm4.h', 'bsd/dev/santoni_gpu_pm4.c',
    'bsd/dev/santoni_gpu_ir3.h', 'bsd/dev/santoni_gpu_ir3.c',
    'bsd/dev/santoni_gpu_ir3_rules.h',
    'bsd/dev/santoni_gpu_descriptors.h', 'bsd/dev/santoni_gpu_descriptors.c',
    'bsd/dev/santoni_gpu_descriptor_fields.h',
    'bsd/dev/santoni_gpu_raster.h', 'bsd/dev/santoni_gpu_raster.c',
    'bsd/dev/santoni_gpu_raster_rules.h',
    'bsd/dev/santoni_gpu_raster_fields.h',
    'bsd/dev/santoni_gpu_raster_batch.h', 'bsd/dev/santoni_gpu_raster_batch.c',
)
MODULES = (
    'santoni_gpu_graphics.c', 'santoni_gpu_pm4.c', 'santoni_gpu_ir3.c',
    'santoni_gpu_descriptors.c', 'santoni_gpu_raster.c', 'santoni_gpu_raster_batch.c',
)

class MetalKernelTests(unittest.TestCase):
    def test_multiclient_and_compute(self):
        with tempfile.TemporaryDirectory(prefix='metal-ktest-') as tmp:
            src = Path(tmp) / 'src'
            reconstruct(src, targets=FILES)
            dev = src / 'bsd/dev'
            cc = shutil.which('clang') or 'clang'
            for label, flags in (
                ('O0', ['-O0']),
                ('O2', ['-O2']),
                ('asan_ubsan', ['-O2', '-g', '-fsanitize=address,undefined',
                                '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']),
            ):
                binary = Path(tmp) / ('test_metal_' + label)
                res = subprocess.run([
                    cc, '-std=c11', *flags, '-Wall', '-Wextra', '-Werror',
                    '-DARM64_BOARD_CONFIG_SANTONI', '-I' + str(dev),
                    str(ROOT / 'tests/test_santoni_gpu_metal_kernel.c'),
                    *[str(dev / m) for m in MODULES], '-o', str(binary),
                ], capture_output=True, text=True, timeout=120)
                self.assertEqual(res.returncode, 0, res.stderr)
                run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=60)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

if __name__ == '__main__':
    unittest.main(verbosity=2)
