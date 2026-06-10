#!/usr/bin/python3
from argparse import ArgumentParser
from urllib.parse import urlparse
from io import BytesIO
import email
import email.message
import email.header
import base64
import re
import hashlib
import random
import string
import json
try:
    from bs4 import BeautifulSoup
    from PIL import Image
    from pyzbar.pyzbar import decode
    import requests
except ImportError as e:
    # pip install pyzbar bs4 requests Pillow
    print('[-] ' + ','.join(e.args)+ ',Please install it first !')

def get_md5(data:bytes)->str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.md5(data).hexdigest()

def random_str(length:int=8) -> str:
    return ''.join(random.sample(string.ascii_letters + string.digits, length))
def decode_str(code:str) -> str:
    if code and isinstance(code, str) and code.startswith('=?'):
        try:
            return email.header.decode_header(code)[0][0].decode()
        except:
            return code
    else:
        return code
def print_data(data:list, title:str='', max_len:int=4):
    if title:
        padding = (100 - len(title))//2
        print(f"{'-'*padding}{title}{'-'*padding}")

    index = 1
    for item in data:
        if isinstance(item, dict):
            print(f"{index:<{max_len}}: {item['url']}")
        elif isinstance(item, (tuple, set)):
            print(f"{item[0]:<{max_len}}: {item[1]}")
        elif isinstance(item, str):
            print(f"{index:<{max_len}}: {item}") if len(item) < 200 else print(item)
        index += 1
        print('-' * 100)
def print_tree(tree:dict, key:str='name', step:int=0):
    print(f"{((' │   ' * (step-1) +' └────')) if step > 0 else ''}{' ['+tree.get('position')+']' if tree.get('position') else ''} {tree.get(key, '') or tree.get('type')} (size:{tree.get('size')} bit)")
    for child in tree.get('children'):
        print_tree(child, key, step+1)
def get_struct(payload:email.message.Message) -> dict:
    if isinstance(payload, str):
        payload = email.message_from_string(payload)
    if payload.is_multipart():
        tmp = {
            'name': "M",
            'type': payload.get_content_type(),
            'size': payload.get_payload(decode=True).__sizeof__(),
            'position': payload.get_content_disposition(),
            'payload'  : payload,
            'children': []
        }
        for p in payload.get_payload():
            tmp['children'].append(get_struct(p))
        return tmp
    else:
        return {
            'name': ''.join(get_header_item(payload.get_filename())) if payload.get_filename() else '',
            'type': payload.get_content_type(),
            'size': payload.get_payload(decode=True).__sizeof__(),
            'position': payload.get_content_disposition() or ('inline' if payload.get('content-id') else ''),
            'payload'  : payload,
            'children': []
        }
    
def get_headers(eml:email.message.Message, decode=False) -> set:
    eml_header = []
    max_len = 0
    if isinstance(eml, str):
        eml = email.message_from_string(eml)
    if isinstance(eml, email.message.Message):
        for k, v in eml.items():
            max_len = max(max_len, len(k))
            eml_header.append((k, get_header_item(v) if decode else [v]))
    return max_len, eml_header

def get_header_item(item:str) -> list:
    try:
        ret = []
        for k, v in email.header.decode_header(item):
            if isinstance(k, bytes) and v in (None, 'unknown-8bit'):
                v = 'utf-8'
            ret.append(k.decode(v) if v else k)
        return [''.join(ret)]
    except Exception as e:
        return [','.join(e.args)]
def get_attachments(eml:email.message.Message) -> list:
    if isinstance(eml, str):
        eml = email.message_from_string(eml)
    attachment_list = []
    if eml.is_multipart():
        for payload in eml.get_payload():
            attachment_list += get_attachments(payload)
    elif eml.get_content_disposition() in ('attachment','inline'):
        attachment_list += [{
            'url'   : ';'.join(get_header_item(eml.get_filename())),
            'value' : eml,
        }]
    return attachment_list

def get_url(eml:email.message.Message) -> list:
    if isinstance(eml, str):
        eml = email.message_from_string(eml)
    url_list = []
    if eml.is_multipart():
        for payload in eml.get_payload():
            url_list += get_url(payload)
    elif eml.get_content_subtype() == 'html':
        soup = BeautifulSoup(eml.get_payload(decode=True), 'html.parser')
        for a in soup.find_all('a'):
            if a.get('href') is None:
                continue
            else:
                url_list.append({
                    'url': a.get('href').strip(),
                    'value': a.get_text().strip()
                })
    return url_list

def get_image(eml:email.message.Message) -> list:
    if isinstance(eml, str):
        eml = email.message_from_string(eml)
    image_list = []
    if eml.is_multipart():
        for payload in eml.get_payload():
            image_list += get_image(payload)
    elif eml.get_content_subtype() == 'html':
        soup = BeautifulSoup(eml.get_payload(decode=True), 'html.parser')
        for img in soup.find_all('img'):
            if img.get('src') is None:
                continue
            else:
                if not img.get('src').startswith('cid:'):
                    image_list.append({
                        'url': img.get('alt') or img.get_text() or get_image_name(img.get('src')),
                        'value': get_image_content(img.get('src'))
                    })
    elif eml.get_content_maintype() == 'image':
        image_list.append({
            'url': decode_str(eml.get_filename()),
            'value': eml.get_payload(decode=True)
        })
    return image_list
def get_image_name(value:str) -> str:
    if value.startswith('data:image/'):
        m = re.search(r'data:image\/(?P<p_t>\w+);(?:\w+),', value)
        return f"unname_{random_str(5).lower()}.{m.group('p_t')}"
    elif value.startswith('http'):
        m = urlparse(value).path
        if m:
            return m
    return f"unname_{random_str(5).lower()}.unknowntype"

def get_image_content(payload:str) -> bytes:
    if payload.startswith('data:image/'):
        m = re.search(r'data:image\/(?:\w+);(?:\w+),(?P<p_d>[\w\/\+=]+)', payload)
        return base64.b64decode(m.group('p_d'))
    elif payload.startswith('http'):
        resp = requests.get(payload, stream=True, headers={'User-Agent': 'Mozilla/5.0'})
        if resp.status_code != 200:
            print(f"[-] Loadding image failed: {payload}, status code: {resp.status_code}")
            return None
        return resp.content
    print(f"[-] Get image content failed: {payload}, unsupported image type")
    return None

def get_qrcode(image:bytes) -> str:
    bin_img = BytesIO(image)
    img = Image.open(bin_img)
    data = decode(img)
    qrcode = []
    if isinstance(data, list) and len(data) > 0:
        for item in data:
            qrcode.append(item.data.decode())
    return qrcode
def get_content(payload:email.message.Message) -> dict:
    if isinstance(payload, str):
        payload = email.message_from_string(payload)
    rets = []
    if payload.is_multipart():
        for p in payload.get_payload():
            r = get_content(p)
            if r:
                rets += r
    elif not payload.get_filename():
            rets.append(payload.get_payload(decode=True).decode(payload.get_content_charset() or 'utf8'))
    return rets
def main(args:dict):
    if args["json"]:
        json_data = {}
    with open(args["input"], "r", encoding="utf-8") as f:
        data = f.read()
    if args["header"]:
        max_len, headers = get_headers(data, True)
        print_data(headers, title='HEADER', max_len=max_len) if not args["json"] else None
        for k, v in headers:
            if args["json"]:
                json_data.setdefault("headers", {})
                if k not in json_data["headers"]:
                    json_data.setdefault("headers", {})[k] = v
                else:
                    json_data["headers"][k] += v
    if args["link"]:
        links = get_url(data)
        print_data(links, title='LINK', max_len=4) if not args["dump"] and not args["json"] else None
        if args["json"]:
            json_data.setdefault("links", [])
            for item in links:
                json_data["links"].append(item["url"])
    if args["attachment"]:
        attachments = get_attachments(data)
        print_data(attachments, title='ATTACHMENT', max_len=4) if not args["dump"] and not args["json"] else None
        if args["json"]:
            json_data.setdefault("attachments", [])
            for item in attachments:
                json_data["attachments"].append(item["url"])
        if args["dump"]:
            for item in attachments:
                with open(f'{item.get("url")}', 'wb') as f:
                    f.write(item.get('value').get_payload(decode=True))
                    print(f"[+] Dumped: {item.get('url')}")
    if args["content"]:
        contents = get_content(data)
        print_data(contents, title='CONTENT', max_len=4) if not args["dump"] and not args["json"] else None
        if args["json"]:
            json_data.setdefault("content", [])
            for item in contents:
                json_data["content"].append(item)
        if args["dump"]:
            for item in contents:
                file_name = f"eml_content_{random_str().lower()}.html"
                with open(file_name, 'w', encoding='utf-8') as f:
                    f.write(item)
                    print(f"[+] Dumped: {file_name}")
    if args["image"]:
        images = get_image(data)
        print_data(images, title='IMAGE', max_len=4) if not args["dump"] and not args["json"] else None
        if args["json"]:
            json_data.setdefault("images", [])
            for item in images:
                json_data["images"].append(item["url"])
        if args["dump"]:
            for item in images:
                with open(item["url"], 'wb') as f:
                    f.write(item["value"])
                    print(f"[+] Dumped: {item['url']}")
    if args["qrcode"]:
        qrcode = []
        for item in get_image(data):
            qrcode += get_qrcode(item["value"])
        print_data(qrcode, title='QRCODE', max_len=4) if not args["dump"] and not args["json"] else None
        if args["json"]:
            json_data.setdefault("qrcodes", []).extend(qrcode)
    if args["tree"]:
        struct_tree = get_struct(data)
        print_tree(struct_tree)

    if args["json"]:
        with open("output.json", 'w', encoding='utf-8') as f:
            f.write(json.dumps(json_data, ensure_ascii=False))
            print(f"[+] Dumped: output.json")

if __name__ == "__main__":
    parser = ArgumentParser(description="EMLDump CLI tool.")
    parser.add_argument(
        "-i", "--input", type=str, help="Specify the input eml file", required=True
    )
    parser.add_argument(
        "-a", "--attachment", action="store_true", default=False, help="Show attachments in the output"
    )
    parser.add_argument(
        "-H", "--header", action="store_true", default=False, help="Show headers in the output"
    )
    parser.add_argument(
        "-l", "--link", action="store_true", default=False,  help="Show links in the output"
    )
    parser.add_argument(
        "-d", "--dump", action="store_true", default=False,  help="Dump the attachments/images/content to files"
    )
    parser.add_argument(
        "-c", "--content", action="store_true", default=False,  help="Show content in the output"
    )
    parser.add_argument(
        "-p", "--image", action="store_true", default=False, help="Show images in the output"
    )
    parser.add_argument(
        "-q", "--qrcode", action="store_true", default=False, help="Show QR code in the output(just support image)"
    )
    parser.add_argument(
        "-j", "--json", action="store_true", default=False, help="Save the output to json file"
    )
    parser.add_argument(
        "-t", "--tree", action="store_true", default=False, help="Show tree structure in the output"
    )
    args = vars(parser.parse_args())
    if args["input"] is None or args["input"] == "":
        parser.print_help()
        exit(1)
    main(args)
