import tempfile
from pathlib import Path
from PIL import Image
from desktop_pro.zanpath_image_pro import batch_process_folder

def test_image_watermark_studio():
    root = Path(__file__).parent
    html = (root / 'index.html').read_text(encoding='utf-8')
    assert 'processAll' in html and 'wmPos' in html
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        src = t / 'raw'; src.mkdir()
        out = t / 'out'
        for i in range(3):
            Image.new('RGB', (2200, 1400), (200, 230, 250)).save(src / f'raw_{i}.png')
        rows = batch_process_folder(src, out, fmt='webp', max_width=1600, watermark='© ZanpathShop', tiled=True, prefix='sky-mug')
        assert len(rows) == 3
        assert (out / 'sky-mug-001.webp').exists()
        assert (out / 'batch_image_report.csv').exists()
        assert Image.open(out / 'sky-mug-001.webp').width == 1600
    print('TEST_OK')

if __name__ == '__main__':
    test_image_watermark_studio()
