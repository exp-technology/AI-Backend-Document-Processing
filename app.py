import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import warnings
warnings.filterwarnings("ignore")
from settings import app, app_env, ip_be, ip_inner, token, layout_parser, source_file, ip_bridge
from flask import jsonify, request, send_file, make_response, Flask
from model.forms import *
import requests as rs, re
from apscheduler.schedulers.background import BackgroundScheduler
import multiprocessing
import service.reader as reader, io
import service.auto_chunking as ac, time, pathlib as pl
# from service.pdf_parser import PdfParser
from datetime import datetime
from waitress import serve
import traceback
import shutil
num_cores = max(multiprocessing.cpu_count() - 2, 2)
if num_cores > 4:
    num_cores = 4
app = Flask(__name__)

def f_emb():
    scheduler.pause_job('embed')
    params_ = {"type": "embed"
               }
    staging_token = token
    headers = {
        'Authorization' : 'Bearer ' + staging_token,
        'Accept': 'application/json'
    }
    links = ip_be
    links_post = ip_be

    #delete file before
    tm = int(time.time() / 60)
    paths = './static/output'
    isExist = os.path.exists(paths)
    if not isExist:
        os.makedirs(paths)
    lf = os.listdir(paths)
    lf = [g for g in lf if len(g) > 12]
    rmf = [g for g in lf if (tm - int(g[:8]) > 59)]
    if rmf:
        [shutil.rmtree(os.path.join(paths, g)) for g in rmf]

    cvt = rs.get(links[0], params=params_, headers=headers)
    if cvt.text:
        if not re.findall("<!doctype html|html", cvt.text.lower()):
            cvt = cvt.text.replace('\\', '')
            cvt = eval(cvt)
            queue = cvt['id']
            url = cvt['data']['file_url']
            url = url.replace(" ", "%20")
            storage_id = cvt['data']['storage_id']
            now = datetime.now()
            dt_string = now.strftime("%d/%m/%Y %H:%M:%S")
            print('Start Processing chunking at: ', dt_string, '\nfile : ', url)
            overlay = ac.Overlay()
            r = reader.Reader()
            text = r.reader(url, source=source_file)
            dt = {}
            dt['type'] = "embed_res"
            dt['data'] = {}
            dtt = dt['data']
            dt['event_id'] = queue
            dtt['storage_id'] = storage_id
            try:
                headers['Content-Type'] = "application/json"
                if type(text) == list and text[0] == False:
                    # error
                    chunks = []
                    content = ""
                    d_url = ""
                    name_file = ""
                else:
                    chunks = overlay.overlay(text[0])
                    d_url = "http://{}/conversion/".format(ip_bridge) + text[1]
                    name_file = text[-1]
                    if text[1] == "no convert":
                        name_file = ""
                        d_url = ""
                    content = text[0]

                if os.path.exists(text[2]):
                    os.remove(text[2])

                dtt['content'] = content
                dtt['chunk'] = chunks
                dtt['file'] = d_url
                dtt['file_name'] = name_file

                if layout_parser == "True":
                    if text[1] == "no convert":
                        pdf_url = url
                        static = False
                    else:
                        filename = text[2].split('.')
                        filename.pop()
                        filename = filename + ['pdf']
                        filename = ".".join(filename)
                        pdf_url = f"./static/rei/{text[1]}_{filename}"
                        static = True
                    
                    dtt['element'] = []
                    # pdf_parser = PdfParser()
                    # dtt['element'] = pdf_parser.pdf_parser(pdf_url=pdf_url, static=static, pdf_name=cvt['data']['filename'])
                else:
                    dtt['element'] = []
                    for chunk in chunks:
                        dtt['element'].append({
                            "content": chunk,
                            "type": "text",
                            "bbox": [0, 0, 1, 1],
                            "page": 1,
                            "media": [],
                            "chunk": [chunk]
                        })
                        
            except Exception as e:
                dtt['chunk'] = []
                dtt['file'] = None
                dtt['file_name'] = None
                dtt['element'] = []
                traceback.print_exc()
                print('Finished With Error')
                
            rs.post(links_post[0], json=dt, headers=headers)
            now = datetime.now()
            dt_string = now.strftime("%d/%m/%Y %H:%M:%S")
            print('Finished Processing Chunking at:', dt_string)
    scheduler.resume_job('embed')

def f_up_dms():
    scheduler.pause_job('dms')
    # params_ = {"type": "embed",
    #            "api_token": "rmB58DfwNfgF5RXT0f7yD1oftOdW272MXAqOe5PXRau8dIBBGiLSo5VWompvHR9qS7cULrvltwSacjnF"
    #            }
    params_ = {"type": "ocrc"
               }
    staging_token = token
    headers = {
        'Authorization' : 'Bearer ' + staging_token,
        'Accept': 'application/json'
    }
    links = ip_be
    links_post = ip_be
    cvt = rs.get(links[0], params=params_, headers=headers)
    if cvt.text:
        if not re.findall("<!doctype html|html", cvt.text.lower()):
            cvt = cvt.text.replace('\\', '')
            cvt = eval(cvt)
            queue = cvt['id']
            url = cvt['data']['file_url']
            url = url.replace(" ", "%20")
            storage_id = cvt['data']['storage_id']
            now = datetime.now()
            dt_string = now.strftime("%d/%m/%Y %H:%M:%S")
            print('Start Processing get content at: ', dt_string, '\nfile : ', url)
            # url = request.form.get('url')
            # queue = request.form.get('id')
            overlay = ac.Overlay()
            r = reader.Reader()
            text = r.reader(url, False)
            dt = {}
            dt['type'] = "ocrcr"
            dt['data'] = {}
            dtt = dt['data']
            dt['event_id'] = queue
            dtt['storage_id'] = storage_id
            headers['Content-Type'] = "application/json"
            if type(text) == list:
                #error
                text = ""
            dtt['content'] = text
            rs.post(links_post[0], json=dt, headers=headers)
            now = datetime.now()
            dt_string = now.strftime("%d/%m/%Y %H:%M:%S")
            print('Finished Processing get content at:', dt_string)
    scheduler.resume_job('dms')

@app.route('/conversion/<fname>', methods=['GET'])
def download_conversion(fname):
    try:
        mimetypes = [[".doc", "application/msword"],
                     [".docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
                     [".ppt", "application/vnd.ms-powerpoint"],
                     [".pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"],
                     [".pdf", "application/pdf"],
                     [".xls", "application/xls"],
                     [".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]]
        exp = request.args.get('expiry')
        tm = int(time.time()/60)
        paths = './static/rei'
        lf = os.listdir(paths)
        lf = [g for g in lf if len(g) > 12]
        rmf = [g for g in lf if (tm - int(g[:8]) > 59)]
        if rmf:
            [os.remove(os.path.join(paths, g)) for g in rmf]
            if tm - int(fname[:8]) > 59:
                return {
                "status": 400,
                "error" : "file expired"
            }
        file = [g for g in lf if fname in g]
        if not file:
            dt = {
                "status": 400,
                "error" : "file not found"
            }
            return dt
        else:
            file = file[0]
            with open(os.path.join(paths , file), 'rb') as ff:
                f_bytes = ff.read()
            exts = pl.Path(file).suffix.lower()
            mim = [g[1] for g in mimetypes if exts in g[0]]
            mim = mim[0]
            resp = make_response(send_file(io.BytesIO(f_bytes),
                                           attachment_filename=file,
                                           mimetype=mim
                                           ))
        return resp
    except Exception as e:
        dt = {
            "status": 400,
            "error": str(e)
        }
        return dt

if __name__ == "__main__":
    scheduler = BackgroundScheduler()
    scheduler.add_job(id='embed', func=f_emb, trigger="interval", seconds=5, max_instances=1)
    # scheduler2 = BackgroundScheduler()
    scheduler.add_job(id='dms', func=f_up_dms, trigger="interval", seconds=5, max_instances=1)
    scheduler.start()
    # app.run(host="127.0.0.1", port=5001, debug=True, threaded=True, use_reloader=True)
    # app.run(host="0.0.0.0", port=5000, use_reloader=False, debug=False)
    serve(app,host="0.0.0.0", port=5000)