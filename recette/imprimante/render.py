"""Simulateur ESC/POS : rend les octets envoyés à l'imprimante en image de ticket."""
import sys, json, qrcode
from PIL import Image, ImageDraw, ImageFont
def render(data, dots, out):
    cols = 48 if dots == 576 else 32; cw = dots // cols; F = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
    canvas = Image.new('L', (dots, 6000), 255); d = ImageDraw.Draw(canvas); y = 10; al = 0; bold = 0; big = 0; line = ''; qrd = b''
    def flush():
        nonlocal y, line
        sz = cw * (2 if big else 1); f = ImageFont.truetype(FB if bold else F, int(sz * 1.65)); w = len(line) * sz
        x = 0 if al == 0 else (dots - w) // 2 if al == 1 else dots - w
        d.text((x, y), line, font=f, fill=0); y += int(sz * 2.1); line = ''
    i = 0
    while i < len(data):
        b = data[i]
        if b == 0x1b:
            c = data[i + 1]
            if c == 0x40: i += 2; continue
            if c == 0x61: al = data[i + 2]; i += 3; continue
            if c == 0x45: bold = data[i + 2]; i += 3; continue
            if c == 0x64: y += 24 * data[i + 2] // 2; i += 3; continue
        if b == 0x1d:
            c = data[i + 1]
            if c == 0x21: big = data[i + 2] != 0; i += 3; continue
            if c == 0x28 and data[i + 2] == 0x6b:
                L = data[i + 3] + data[i + 4] * 256; fn = data[i + 6:i + 8]; body = data[i + 5:i + 5 + L]
                if body[:3] == bytes([0x31, 0x50, 0x30]): qrd = bytes(body[3:])
                if body[:3] == bytes([0x31, 0x51, 0x30]):
                    q = qrcode.make(qrd.decode(), box_size=4, border=1).convert('L'); x = (dots - q.width) // 2 if al == 1 else 0; canvas.paste(q, (x, y)); y += q.height + 6
                i += 5 + L; continue
            if c == 0x76 and data[i + 2] == 0x30:
                W = data[i + 4] + data[i + 5] * 256; H = data[i + 6] + data[i + 7] * 256; raw = data[i + 8:i + 8 + W * H]
                img = Image.new('1', (W * 8, H), 1); px = img.load()
                for yy in range(H):
                    for xx in range(W * 8):
                        if raw[yy * W + xx // 8] & (0x80 >> (xx % 8)): px[xx, yy] = 0
                x = (dots - W * 8) // 2 if al == 1 else 0; canvas.paste(img.convert('L'), (x, y)); y += H; i += 8 + W * H; continue
        if b == 10: flush(); i += 1; continue
        line += chr(b); i += 1
    t = canvas.crop((0, 0, dots, y + 10)); pad = 30
    paper = Image.new('RGB', (dots + 2 * pad, t.height + 2 * pad), (252, 250, 245)); paper.paste(Image.merge('RGB', (t, t, t)).point(lambda v: 40 if v < 128 else 250), (pad, pad))
    bg = Image.new('RGB', (paper.width + 80, paper.height + 80), (232, 226, 214)); bg.paste(paper, (40, 40)); bg.save(out)
if __name__ == '__main__':
    render(bytes(json.load(open(sys.argv[1]))), int(sys.argv[2]), sys.argv[3])
