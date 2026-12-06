__author__ = "Mas Bon"
__email__ = "ruviotechnology@gmail.com"

import os, json, logging
from sqlalchemy_utils.functions import database_exists as de
from flask_wtf.csrf import CSRFProtect
from flask import Flask, request
from flask_migrate import Migrate
from config.config import *
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
load_dotenv()

__basedir__ = os.path.abspath(os.path.dirname(__file__))
database_file = database_file
rootdir = project_dir

app = Flask(__name__)
app.config.from_object(Config)
config = app.config
login = LoginManager(app)
app.url_map.strict_slashes = False

login.login_view = 'login'
db = SQLAlchemy(app)
migrate = Migrate(app, db)
token = "khsgrsjkrgfjeswr"
# print(request.host_url)
# try:
from model import database
# from routes import base_routes, mhs_routes
database = database
# routes = routes
    # print('ok')
# except:
#     pass

# __all__ = ["routes","database","config", "app"]

app_env = os.getenv('app_env')
layout_parser = os.getenv('layout_parser')
semantic_chunk = os.getenv('semantic_chunk')
ip_be = [os.getenv('ipbe')]
ip_inner = [os.getenv('ip_inner')]
token = os.getenv('token')
source_file = os.getenv('source_file')

if os.getenv('ip_bridge'):
    ip_bridge = os.getenv('ip_bridge')
else:
    ip_bridge = "172.17.0.1:5001"
