"""Small deterministic notebook with multiple saved output formats."""
import base64
import struct
import zlib


def png_bytes():
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    width, height = 240, 100
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            bar = (30 <= x < 65 and y >= 55) or (95 <= x < 130 and y >= 30) or (160 <= x < 195 and y >= 10)
            rows.extend((55, 125, 195) if bar and y < 90 else (255, 255, 255))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB',width,height,8,2,0,0,0)) + chunk(b'IDAT',zlib.compress(bytes(rows))) + chunk(b'IEND',b'')


PNG = base64.b64encode(png_bytes()).decode()
SVG = '''<?xml version="1.0"?>
<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">
<svg xmlns="http://www.w3.org/2000/svg" width="640" height="220" viewBox="0 0 640 220">
<rect width="640" height="220" fill="white"/>
<path d="M50 20V185H610" stroke="#555" fill="none"/>
<path d="M70 165L170 130L270 145L370 85L470 65L580 30" stroke="#377dc3" stroke-width="3" fill="none"/>
<text x="240" y="212" font-family="sans-serif" font-size="14">Saved observations</text>
</svg>'''


def code(source, outputs=(), count=1):
    return {'cell_type':'code', 'metadata':{}, 'source':source, 'execution_count':count, 'outputs':list(outputs)}


def rich(data, kind='display_data', **kwargs):
    result={'output_type':kind, 'data':data, 'metadata':{}}
    result.update(kwargs)
    return result


def notebook():
    value = {'nbformat':4,'nbformat_minor':5,
      'metadata':{'language_info':{'name':'python','pygments_lexer':'ipython3'},'kernelspec':{'language':'python'}},
      'cells':[
        {'cell_type':'markdown','metadata':{},'source':'# Notebook preview\n\nMarkdown, code, math, and saved results in one document. The identity $e^{i\\pi}+1=0$ renders inline.\n\n## Saved results'},
        code('print("Hello from a saved notebook")', [{'output_type':'stream','name':'stdout','text':['Hello from a saved notebook\n']}]),
        code('summary', [rich({'text/html':'<style>.dataframe { color: red }</style><table class="dataframe"><thead><tr><th>Observation</th><th>Value</th></tr></thead><tbody><tr><td>A</td><td>12</td></tr><tr><td>B</td><td>24</td></tr></tbody></table>','text/plain':'Observation Value\nA 12\nB 24'}, 'execute_result',execution_count=2)], 2),
        code('plt.plot(observations)\nplt.show()', [rich({'image/svg+xml':SVG,'text/plain':'<Figure with 1 Axes>'})], 3),
        code('plt.bar(labels, values)\nplt.show()', [rich({'image/png':PNG,'text/plain':'<Figure with 1 Axes>'})], 4),
        {'cell_type':'markdown','metadata':{},'source':'## Mathematics\n\n$$\\int_0^1 x^2\\,dx = \\frac{1}{3}$$\n\nThe cells and their saved outputs remain fully visible. Use the usual reading tools, search, zoom, copy, and print.'},
        code('result', [rich({'text/latex':r'$\frac{1}{3}$'},'execute_result',execution_count=5)],5),
      ]}

    for index, cell in enumerate(value["cells"]):
        cell["id"] = f"example-{index}"
    return value
