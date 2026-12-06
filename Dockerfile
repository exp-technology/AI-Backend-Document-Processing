FROM python:3.9
COPY . /opt/rei

WORKDIR /opt/rei

RUN apt-get update &&\
   apt install libreoffice tesseract-ocr ghostscript poppler-utils -y
RUN pip install -r requirements.txt --no-cache-dir
# RUN python -m pip install 'git+https://github.com/facebookresearch/detectron2.git' --no-cache-dir
# RUN pip install -U 'git+https://github.com/nikhilweee/iopath' --no-cache-dir

EXPOSE 5000

ENTRYPOINT [ "python", "-u", "app.py" ]