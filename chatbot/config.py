import datetime
import json
import time

from .models import ChatbotUser


def is_json(arr):
   try:
      json.loads(arr)
      return True
   except:
      return False


def rupiah(angka):
   return f"Rp {'{:20,.2f}'.format(angka).replace('.',',').replace(',','.','{:20,.2f}'.format(angka).count(',')).lstrip()}"


def today_unix():
   now = datetime.datetime.now()
   return int(time.mktime(datetime.datetime(now.year, now.month, now.day).timetuple()))


def _expand(entries, service_handle):
   return [
      [entry[0], entry[1].replace("{SERVICE_HANDLE}", service_handle), *entry[2:]]
      for entry in entries
   ]


class Config:
   """Admin-row settings, read on demand rather than at import time."""

   def __init__(self, admin):
      variables = json.loads(admin.variables)
      self.SERVICE_NAME = variables["SERVICE_NAME"]
      self.SERVICE_HANDLE = variables["SERVICE_HANDLE"]
      self.socmed_list = _expand(variables["socmed_list"], self.SERVICE_HANDLE)
      self.marketplace_list = _expand(variables["marketplace_list"], self.SERVICE_HANDLE)
      self.contact_list = _expand(variables["contact_list"], self.SERVICE_HANDLE)
      self.payment_method = variables["payment_method"]
      self.TELEGRAM_API_TOKEN = admin.telegram_token
      self.API_KEY = admin.api_key
      self.item_list = json.loads(admin.items_json)


def load_config():
   return Config(ChatbotUser.objects.get(username="admin"))
