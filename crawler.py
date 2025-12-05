import requests
from bs4 import BeautifulSoup

def search_baidu(keyword: str):
    if not keyword:
        return []
    url = 'https://www.baidu.com/s'
    params = {'wd': keyword}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9'
    }
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        r.raise_for_status()
    except Exception:
        return []
    html = r.text
    soup = BeautifulSoup(html, 'html.parser')
    items = []
    for blk in soup.select('div.result, div#content_left div'): 
        a = blk.select_one('h3 a, a')
        if not a:
            continue
        title = a.get_text(strip=True)
        href = a.get('href', '')
        snippet_el = blk.select_one('div.c-abstract, div.c-span-last, div.summary, p')
        snippet = snippet_el.get_text(strip=True) if snippet_el else ''
        if title:
            items.append({'title': title, 'url': href, 'snippet': snippet})
        if len(items) >= 30:
            break
    return items

