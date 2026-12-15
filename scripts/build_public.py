"""Build the public GitHub Pages copy of the dashboard.
Usage: python3 -I build_public.py <dashboard index.html> <out dir> [--show-salary]
- Without --show-salary: salary amounts are replaced with "stated" in the embedded
  data and the "Salary: ..." line under each posting is removed (the KPI count stays).
- Fixes <title> and adds description / Open Graph (LinkedIn preview) meta tags; copies og-image.png.
- og-image.png (1200x627) is evergreen (no numbers); navy, DM Serif Display + Space Grotesk.
"""
import json, re, sys, pathlib
src, out = sys.argv[1], pathlib.Path(sys.argv[2])
show_salary = '--show-salary' in sys.argv
html = pathlib.Path(src).read_text(encoding='utf-8')

def patch_data(m):
    rows = json.loads(m.group(2))
    for r in rows:
        if r.get('Salary (stated)'):
            r['Salary (stated)'] = 'stated'
    return m.group(1) + json.dumps(rows, ensure_ascii=False) + m.group(3)

if not show_salary:
    html, n = re.subn(r'(<script id="tracker-data" type="application/json">)(.*?)(</script>)',
                      patch_data, html, count=1, flags=re.S)
    assert n == 1, 'tracker-data block not found'
    old = "(val(r,'Salary (stated)') ? '<span class=\"salary-line\">Salary: '+esc(val(r,'Salary (stated)'))+'</span>' : '')"
    assert old in html, 'salary-line code not found'
    html = html.replace(old, "''")
    assert not re.search(r'\d{2},\d{3}\s*-\s*\d{2},\d{3} DKK', html), 'salary amount still present'

URL = 'https://nmaciejuniec.github.io/hr-jobs-midtjylland/'
desc = 'Weekly tracker of HR job postings in Region Midtjylland, Denmark: roles, seniority, skills, Danish language requirement and employers.'
meta = ('<title>HR Jobs in Midtjylland · weekly tracker</title>\n'
        f'<meta name="description" content="{desc}">\n'
        '<meta property="og:title" content="HR Jobs in Midtjylland">\n'
        f'<meta property="og:description" content="{desc}">\n'
        '<meta property="og:type" content="website">\n'
        f'<meta property="og:url" content="{URL}">\n'
        f'<meta property="og:image" content="{URL}og-image.png?v=2">\n'
        '<meta property="og:image:width" content="1200">\n'
        '<meta property="og:image:height" content="627">\n'
        '<meta property="og:image:alt" content="HR Jobs in Midtjylland, weekly tracker of HR job postings">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:image" content="{URL}og-image.png?v=2">\n'
        f'<link rel="canonical" href="{URL}">\n')
html = html.replace('<title>HR Job Market Snapshot</title>\n', '', 1)
html = html.replace('</head>', meta + '</head>', 1)
html = html.replace('<html>', '<html lang="en">', 1)
out.mkdir(parents=True, exist_ok=True)
(out / 'index.html').write_text(html, encoding='utf-8')
(out / '.nojekyll').write_text('')
import shutil
shutil.copy(pathlib.Path(__file__).with_name('og-image.png'), out / 'og-image.png')  # social preview, keep in repo
print('ok', len(html), 'bytes, salary shown' if show_salary else 'salary hidden')
