from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
from pdfminer.converter import TextConverter
from pdfminer.layout import LAParams
from pdfminer.pdfpage import PDFPage
from io import BytesIO, StringIO, BufferedReader
from urllib.request import urlopen, Request
import re, gc, pathlib as pl, os.path as p, pytesseract as pt, os
from docx import Document as dc
from pptx import Presentation as px
from pdf2image import convert_from_bytes as cb
from platform import platform as plat
from PIL import Image as im
from ocrmypdf import ocr
import img2pdf as ip, random as rd, time as tm
import string as ss, chardet as cd, subprocess as sp
import gdown
from docling.chunking import HierarchicalChunker
from docling.document_converter import DocumentConverter

class Reader:
    def reader(self, file, include_url=True, source='aws'):
        if source == 'drive':
            names = gdown.download(file, quiet=False)
            extt = names.split(".")[-1]
            url = False
            in_file = open(names, "rb")
            file_bytes = in_file.read()
            text = self.ocr_pdf(file_bytes)
            in_file.close()
        else:
            file_bytes = urlopen(Request(file, headers={'User-Agent': 'Mozilla/5.0'})).read()
            extt = self.form_check(file+"?sddsd")
            names = self.name_check(file)
            url = True

        try:
            if extt == "pdf":
                if source == 'drive':
                    text = self.extract_pdf_pdfminer(names, url=url)
                else:
                    text = self.extract_pdf_pdfminer(file_bytes, url=url)
                text_def = text

                if len(text) < 20:
                    text = self.ocr_pdf(file_bytes)
                    
                if include_url:
                    if len(text_def) < 20:
                        d_url = self.pdf_pdf(file_bytes, names)
                    else:
                        d_url = "no convert"
                        # new_names = self.file_saver(names)
                        # with open('./' + new_names, 'wb') as bb:
                        #     bb.write(file_bytes)
                        # d_url = (os.path.split(new_names)[-1])[:14]
            elif extt in ["docx", "doc"]:
                # text = self.extract_docx_py(file_bytes)
                text = self.extract_docx_libre(file_bytes, extt)
                if include_url:
                    # sementara
                    names = self.name_check(file)
                    names = names.replace(pl.Path(names).suffix, '.pdf')
                    new_names = self.file_saver(self.name_check(file))
                    with open('./' + new_names, 'wb') as bb:
                        bb.write(file_bytes)
                    path_f = os.path.split(new_names)[0]
                    try:
                        self.docx_pdf(path_f, new_names)
                    except Exception as e:
                        print(e)
                    d_url = (os.path.split(new_names)[-1])[:14]
            elif extt in ["pptx", "ppt"]:
                if extt == 'pptx':
                    text = self.extract_pptx_py(file_bytes)
                else:
                    text = ""
                if include_url:
                    # sementara
                    names = self.name_check(file)
                    names = names.replace(pl.Path(names).suffix, '.pdf')
                    new_names = self.file_saver(self.name_check(file))
                    with open('./' + new_names, 'wb') as bb:
                        bb.write(file_bytes)
                    path_f = os.path.split(new_names)[0]
                    self.pptx_pdf(path_f, new_names)
                    if extt == "ppt":
                        with open(new_names.replace(pl.Path(new_names).suffix, '.pdf'), 'rb') as rb:
                            text = self.ocr_pdf(rb.read())
                    d_url = (os.path.split(new_names)[-1])[:14]
            elif extt == "txt":
                unic = cd.detect(file_bytes)
                text = file_bytes.decode(unic['encoding'])
                if include_url:
                    # sementara
                    names = self.name_check(file)
                    names = names.replace(pl.Path(names).suffix, '.pdf')
                    new_names = self.file_saver(self.name_check(file))
                    with open('./' + new_names, 'wb') as bb:
                        bb.write(file_bytes)
                    path_f = os.path.split(new_names)[0]
                    try:
                        self.txt_pdf2(path_f, new_names)
                    except Exception as e:
                        print(e)
                    d_url = (os.path.split(new_names)[-1])[:14]
                # unic = cd.detect(file_bytes)
                # text = file_bytes.decode(unic['encoding'])
                # if include_url:
                #     names = self.name_check(file).replace(pl.Path(self.name_check(file)).suffix, '.pdf')
                #     d_url = self.txt_pdf(text, names)
            elif extt in ["jpg", "jpeg", "png"]:
                text = self.extract_image(file_bytes)
                if include_url:
                    names = self.name_check(file).replace(pl.Path(self.name_check(file)).suffix, '.pdf')
                    d_url = self.img_pdf(file_bytes, names)
            elif extt in ["xlsx", "xls"]:
                text = self.extract_xlsx_docling(file_bytes, extt)
                if include_url:
                    # sementara
                    names = self.name_check(file)
                    names = names.replace(pl.Path(names).suffix, '.pdf')
                    new_names = self.file_saver(self.name_check(file))
                    with open('./' + new_names, 'wb') as bb:
                        bb.write(file_bytes)
                    path_f = os.path.split(new_names)[0]
                    try:
                        self.xlsx_pdf(path_f, new_names)
                    except Exception as e:
                        print(e)
                    d_url = (os.path.split(new_names)[-1])[:14]
            else:
                return [False, "error, extension not include in list"]
        except Exception as e:
            return [False, e]
        if include_url:
            return [text, d_url, names]
        
        return text

    def reader_chat(self, file):
        # file_bytes = urlopen(Request(file, headers={'User-Agent': 'Mozilla/5.0'})).read()
        text = self.extract_pdf_pdfminer(file, url=True)
        return text

    def extract_pdf_pdfminer(self, pdf_file, url=False):
        """
                :param pdf_file: PDF file
                :param url: Link input
                :return: Extracted text from PDF file
                """
        laparams = LAParams()  # (line_margin=0.1)
        # laparams.char_margin = float(50)
        per_hal = []
        if url:
            with BytesIO(pdf_file) as fp, StringIO() as output_string:
                rsrcmgr = PDFResourceManager()
                device = TextConverter(rsrcmgr, output_string, laparams=laparams)
                interpreter = PDFPageInterpreter(rsrcmgr, device)
                for page in PDFPage.get_pages(fp, check_extractable=False, ):
                    interpreter.process_page(page)
                text = output_string.getvalue()
                text = str(re.sub(r'[^\x00-\x7F“”]+', ' ', text))
                gc.collect()
                return text
        else:
            with open(pdf_file, "rb") as fp, StringIO() as output_string:
                rsrcmgr = PDFResourceManager()
                device = TextConverter(rsrcmgr, output_string, laparams=laparams)
                interpreter = PDFPageInterpreter(rsrcmgr, device)
                try:
                    for page in PDFPage.get_pages(fp, check_extractable=False, ):
                        interpreter.process_page(page)
                        temps = StringIO()
                        device2 = TextConverter(rsrcmgr, temps, laparams=laparams)
                        interpreter2 = PDFPageInterpreter(rsrcmgr, device2)
                        interpreter2.process_page(page)
                        per_hal.append(temps.getvalue())
                    headss = self.clean_head_foot(per_hal)
                    text = headss
                except:
                    for page in PDFPage.get_pages(fp, check_extractable=False, ):
                        interpreter.process_page(page)
                    text = output_string.getvalue()
                text = str(re.sub(r'[^\x00-\x7F“”]+', ' ', text))
                gc.collect()
                return text

    def extract_docx_py(self, f):
        dcc = BufferedReader(BytesIO(f))
        dcc = dc(dcc)
        text = " ".join([g.text for g in dcc.paragraphs])
        return text

    def extract_docx_libre(self, f, ext):
        p = 'static/rei'
        with open(os.path.join(p, 'buf.{}'.format(ext)), 'wb') as pp:
            pp.write(f)
        if plat()[0] == "W":
            # cat gak bisa di windows
            text = sp.check_output("soffice.exe --headless --cat {}".format("{}/buf.{}".format(p, ext)), shell=True)
            if isinstance(text, bytes):
                enc = cd.detect(text)['encoding']
                if enc != None:
                    text = text.decode(enc)
                else:
                    text = ''
            os.remove(os.path.join(p, 'buf.{}'.format(ext)))
        else:
            text = sp.check_output("libreoffice --headless --cat {}".format("{}/buf.{}".format(p, ext)), shell=True)
            if isinstance(text, bytes):
                enc = cd.detect(text)['encoding']
                text = text.decode(enc)
            os.remove(os.path.join(p, 'buf.{}'.format(ext)))
        return text

    def extract_pptx_py(self, f):
        prs = px(BufferedReader(BytesIO(f)))
        text_collector = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, 'text'):
                    text_collector.append(shape.text)
        text = " ". join(text_collector)
        return text

    def extract_image(self, f):
        if plat()[0] == "W":
            pt.pytesseract.tesseract_cmd = r"""C:\Program Files\Tesseract-OCR\tesseract.exe"""
        text = pt.image_to_string(im.open(BytesIO(f)))
        return text

    def ocr_pdf(self, f):
        if plat()[0] == "W":
            pt.pytesseract.tesseract_cmd = r"""C:\Program Files\Tesseract-OCR\tesseract.exe"""
        mtd_ = 1
        if mtd_:
            b = cb(f, 72)
            text = []
            for g in b:
                text.append(pt.image_to_string(g))
            text = ' '.join(text)
        else:
            save_b = BytesIO()
            ocr(BufferedReader(BytesIO(f)), save_b)
            text = self.extract_pdf_pdfminer(save_b.getvalue(), url=True)
        return text

    def form_check(self, url):
        if url.find('http') > -1:
            url = url[:url.find('?')]
            name = p.split(url)[-1]
            extt = pl.Path(name).suffix
            extt = extt.lower().replace('.', '')
            return extt

    def img_pdf(self, file, name):
        name = name.replace("*", "")
        ly = ip.get_layout_fun((ip.mm_to_pt(210), ip.mm_to_pt(297)), fit=ip.FitMode.shrink)
        new_name = self.file_saver(name).replace(pl.Path(name).suffix, '.pdf')
        a = open(new_name, "wb")
        a.write(ip.convert(file, layout_fun=ly))
        a.close()
        return (os.path.split(new_name)[-1])[:14]

    def pdf_pdf(self, f, names):
        new_name = self.file_saver(names)
        ocr(BufferedReader(BytesIO(f)), new_name)
        return (os.path.split(new_name)[-1])[:14]

    def name_check(self, url):
        if url.find('http') > -1:
            if url.find('?') > -1:
                url = url[:url.find('?')]
            name = p.split(url)[-1]
            return name

    def file_saver(self, name):
        save_dir = "static/rei/"
        hour = str(int(tm.time() / 60))
        code = "".join(rd.choices(ss.ascii_letters + ss.digits, k=5))
        names = save_dir + "_".join([hour, code, name])
        return names

    def txt_pdf(self, file, name):
        if plat()[0] == "W":
            GTK_FOLDER = r'C:\Program Files\GTK3-Runtime Win64\bin'
            os.environ['PATH'] = GTK_FOLDER + os.pathsep + os.environ.get('PATH', '')
            from txt2pdf.core import txt2pdf as tp
            new_name = self.file_saver(name).replace(pl.Path(name).suffix, '.pdf')
            tp(new_name, md_content=file)
        else:
            from txt2pdf.core import txt2pdf as tp
            new_name = self.file_saver(name).replace(pl.Path(name).suffix, '.pdf')
            tp(new_name, md_content=file)
        return (os.path.split(new_name)[-1])[:14]

    def pptx_pdf(self, outdir, name):
        if plat()[0] == "W":
            command = "soffice.exe --headless --convert-to pdf {} --outdir {}".format(name, outdir)
            sp.run(command)
            os.remove(name)
        else:
            command = "libreoffice --headless --convert-to pdf {} --outdir {}".format(name, outdir).split(' ')
            sp.run(command)
            os.remove(name)

    def docx_pdf(self, outdir, name):
        if plat()[0] == "W":
            command = "soffice.exe --headless --convert-to pdf {} --outdir {}".format(name, outdir)
            sp.run(command)
            os.remove(name)
        else:
            command = "libreoffice --headless --convert-to pdf {} --outdir {}".format(name, outdir).split(' ')
            sp.run(command)
            os.remove(name)

    def txt_pdf2(self, outdir, name):
        if plat()[0] == "W":
            command = "soffice.exe --headless --convert-to pdf {} --outdir {}".format(name, outdir)
            sp.run(command)
            os.remove(name)
        else:
            command = "libreoffice --headless --convert-to pdf {} --outdir {}".format(name, outdir).split(' ')
            sp.run(command)
            os.remove(name)

    
    def extract_xlsx_docling(self, f, ext):
        p = 'static/rei'
        with open(os.path.join(p, 'buf.{}'.format(ext)), 'wb') as pp:
            pp.write(f)
        converter = DocumentConverter()
        result = converter.convert("{}/buf.{}".format(p, ext))
        # chunker = HierarchicalChunker()
        # chunk_iter = chunker.chunk(dl_doc=result.document)
        # chunks = list(chunk_iter)
        # text = ""
        # for i, chunk in enumerate(chunks):
        #     text += chunk.text+". "
            
        text = result.document.export_to_markdown()
        return text

    def xlsx_pdf(self, outdir, name):
        if plat()[0] == "W":
            command = "soffice.exe --headless --convert-to pdf {} --outdir {}".format(name, outdir)
            sp.run(command)
            os.remove(name)
        else:
            command = "libreoffice --headless --convert-to pdf {} --outdir {}".format(name, outdir).split(' ')
            sp.run(command)
            os.remove(name)