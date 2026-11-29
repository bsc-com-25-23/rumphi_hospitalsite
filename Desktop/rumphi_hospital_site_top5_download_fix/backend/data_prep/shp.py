"""Minimal pure-Python shapefile + DBF reader (no external libraries)."""
import struct, os

def read_dbf(path):
    with open(path, 'rb') as f:
        head = f.read(32)
        n, hlen, rlen = struct.unpack('<xxxxIHH', head[:12])[0:3] if False else (struct.unpack('<I', head[4:8])[0], struct.unpack('<H', head[8:10])[0], struct.unpack('<H', head[10:12])[0])
        fields = []
        while True:
            d = f.read(32)
            if d[0] == 0x0D: break
            fields.append((d[:11].split(b'\x00')[0].decode('latin1'), chr(d[11]), d[16]))
        enc = 'utf-8'
        cpg = os.path.splitext(path)[0] + '.cpg'
        if os.path.exists(cpg): enc = (open(cpg).read().strip().split(',')[0]) or 'utf-8'
        f.seek(hlen)
        for _ in range(n):
            rec = f.read(rlen)
            if len(rec) < rlen: break
            row, pos = {}, 1
            for name, t, ln in fields:
                raw = rec[pos:pos + ln]; pos += ln
                s = raw.decode(enc, 'replace').strip()
                if t in 'NF':
                    try: row[name] = float(s) if s else None
                    except ValueError: row[name] = None
                else: row[name] = s
            yield row

def read_shp(path, bbox=None):
    """Yield (record_index, shape_type, parts) where parts is list of [(x,y),...] rings/lines or [(x,y)] for points.
    bbox=(xmin,ymin,xmax,ymax) skips shapes whose bbox lies outside it (record_index still counts every record)."""
    with open(path, 'rb') as f:
        f.seek(100)
        i = 0
        while True:
            h = f.read(8)
            if len(h) < 8: break
            _, clen = struct.unpack('>ii', h)
            body = f.read(clen * 2)
            i += 1
            st = struct.unpack('<i', body[:4])[0]
            if st == 0: continue
            if st in (1, 11, 21):
                x, y = struct.unpack('<dd', body[4:20])
                if bbox and not (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]): continue
                yield i - 1, st, [[(x, y)]]
                continue
            if st in (8, 18, 28):
                continue
            xmin, ymin, xmax, ymax = struct.unpack('<4d', body[4:36])
            if bbox and (xmax < bbox[0] or xmin > bbox[2] or ymax < bbox[1] or ymin > bbox[3]): continue
            npart, npts = struct.unpack('<ii', body[36:44])
            parts = list(struct.unpack(f'<{npart}i', body[44:44 + 4 * npart]))
            off = 44 + 4 * npart
            pts = struct.unpack(f'<{2 * npts}d', body[off:off + 16 * npts])
            xy = list(zip(pts[0::2], pts[1::2]))
            parts.append(npts)
            yield i - 1, st, [xy[parts[k]:parts[k + 1]] for k in range(npart)]
