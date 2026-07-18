from django.http import HttpRequest, HttpResponse
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from .models import ChatbotUser, ChatbotCart, ChatbotSale
from .config import is_json, rupiah, today_unix
from hashlib import sha256, sha512
import json
import datetime
import requests
import urllib.parse

def index(request):
   return render(request,("landing.html"))

# Which HTTP verb each (type, data) operation must use. Reads are GET, the
# notification dispatch has side effects and is non-idempotent so it is POST,
# and the field updates are PUT. Anything not listed is an unknown operation.
API_METHODS = {
   ("request", "variables"): "GET",
   ("request", "items"): "GET",
   ("request", "notify"): "GET",
   ("request", "cart"): "GET",
   ("request", "sendnotify"): "POST",
   ("update", "telegram"): "PUT",
   ("update", "notify"): "PUT",
   ("update", "cart"): "PUT",
}

def _method_not_allowed(allowed):
   response = HttpResponse(status=405)
   response['Allow'] = allowed
   return response

# Key-authenticated machine endpoint: CSRF tokens do not apply, and without this
# the non-GET operations would be rejected by CsrfViewMiddleware with a 403.
@csrf_exempt
def api(request):
   data_admin = ChatbotUser.objects.get(username='admin')

   if sha256(request.GET.get('key', '').encode('utf-8')).hexdigest() != sha256((data_admin.api_key or '').encode('utf-8')).hexdigest():
      return HttpResponse("Invalid key", status=401)

   op = (request.GET.get('type'), request.GET.get('data'))
   if op not in API_METHODS:
      return HttpResponse(status=400)

   allowed = API_METHODS[op]
   if request.method != allowed:
      return _method_not_allowed(allowed)

   op_type, op_data = op
   try:
      if op_type == "request":
         if op_data == "variables":
            return HttpResponse(data_admin.variables)
         elif op_data == "items":
            return HttpResponse(data_admin.items_json)
         elif op_data == "notify":
            return HttpResponse(data_admin.notify_id)
         elif op_data == "cart":
            if not request.GET.get('value'):
               return HttpResponse(status=400)
            data_cart = ChatbotCart.objects.filter(username=request.GET["value"])
            if len(data_cart) == 0:
               new_user = ChatbotCart(username=request.GET["value"],items=[])
               new_user.save()
               output = "[]"
            else:
               output = data_cart[0].items
            return HttpResponse(output)
         elif op_data == "sendnotify":
            if not request.GET.get('value'):
               return HttpResponse(status=400)
            notify_target = json.loads(data_admin.notify_id)
            for i in notify_target:
               fetch = requests.get(f'https://api.telegram.org/bot{data_admin.telegram_token}/sendMessage?chat_id={i}&text={urllib.parse.quote(request.GET["value"])}')
            return HttpResponse("Success")
      elif op_type == "update":
         if not request.GET.get('value'):
            return HttpResponse(status=400)
         if op_data == "telegram":
            data_admin.telegram_token = request.GET["value"]
            data_admin.save()
            return HttpResponse("Success")
         elif op_data == "notify":
            if is_json(request.GET["value"]):
               data_admin.notify_id = request.GET["value"]
               data_admin.save()
               return HttpResponse("Success")
            else:
               return HttpResponse(status=400)
         elif op_data == "cart":
            if not request.GET.get('username'):
               return HttpResponse(status=400)
            if is_json(request.GET["value"]):
               data_cart = ChatbotCart.objects.filter(username=request.GET["username"])
               if len(data_cart) == 0:
                  new_user = ChatbotCart(username=request.GET["username"],items=request.GET["value"])
                  new_user.save()
               else:
                  update_cart = ChatbotCart.objects.get(username=request.GET["username"])
                  update_cart.items = request.GET["value"]
                  update_cart.save()
               return HttpResponse("Success")
            else:
               return HttpResponse(status=400)
   except Exception:
      return HttpResponse(status=500)



def admin(request):
   if request.session.get('user') and request.session.get('session'):
      data = ChatbotUser.objects.get(username=request.session['user'])
      if request.session['session'] == data.password:
         response = HttpResponse(status=302)
         response['Location'] = '/dashboard/'
         return response
      else:
         return render(request,("admin.html"))
   else:
      return render(request,("admin.html"))

def dashboard(request):
   TODAY_UNIX = today_unix()
   if request.GET.get('logout') and request.GET['logout'] == "1":
      request.session['user'] = ""
      request.session['session'] = ""
      response = HttpResponse(status=302)
      response['Location'] = '/admin/'
      return response
   elif request.session.get('user') and request.session.get('session'):
      data_admin = ChatbotUser.objects.get(username=request.session['user'])
      if request.session['session'] == data_admin.password:
         data_cart = ChatbotCart.objects.all()
         SOURCE_CODE = "https://github.com/faizath/chatbot-simulation"
         today_data_sales = ChatbotSale.objects.filter(date=TODAY_UNIX)
         total_data_sales = ChatbotSale.objects.all()
         today_income = 0
         today_sales = 0
         total_income = 0
         total_sales = 0
         total_items = len(json.loads(data_admin.items_json))
         total_users = len(data_cart)
         if len(today_data_sales) > 0:
            for i in range(len(today_data_sales)):
               sales_obj = json.loads(today_data_sales[i].sales)
               for j in range(len(sales_obj)):
                  today_income += sales_obj[j][2]*sales_obj[j][3]
                  today_sales += sales_obj[j][2]
         if len(total_data_sales) > 0:
            for i in range(len(total_data_sales)):
               sales_obj = json.loads(total_data_sales[i].sales)
               for j in range(len(sales_obj)):
                  total_income += sales_obj[j][2]*sales_obj[j][3]
                  total_sales += sales_obj[j][2]
         weekly_sales = []
         weekly_revenue = []
         weekly_sales_label = []
         for i in range(1,8):
            weekly_sales_query = ChatbotSale.objects.filter(date=TODAY_UNIX - ((7-i) * 86400))
            unix = datetime.datetime.fromtimestamp(TODAY_UNIX - ((7-i) * 86400))
            if len(weekly_sales_query) > 0:
               weekly_sales_temp = 0
               weekly_revenue_temp = 0
               for j in range(len(weekly_sales_query)):
                  sales_obj = json.loads(weekly_sales_query[j].sales)
                  for k in range(len(sales_obj)):
                     weekly_sales_temp += sales_obj[k][2]
                     weekly_revenue_temp += sales_obj[k][2]*sales_obj[k][3]
               weekly_sales += [weekly_sales_temp]
               weekly_revenue += [weekly_revenue_temp]
            else:
               weekly_sales += [0]
               weekly_revenue += [0]
            weekly_sales_label += [f'{unix.strftime("%b")} {unix.strftime("%d")} {unix.strftime("%Y")}']
         weekly_sales = json.dumps(weekly_sales)
         weekly_revenue = json.dumps(weekly_revenue)
         total_revenue = str(int(total_income))
         if len(total_revenue) == 6:
            total_revenue = f"Rp{total_revenue[0:3]}K"
         else:
            total_revenue = f"Rp{total_revenue[0:-6]}M"
         return render(request,("dashboard.html"),{
            "username":request.session['user'],
            "source_code":SOURCE_CODE,
            "today_income":rupiah(today_income),
            "today_sales":"{:,.0f}".format(today_sales),
            "total_income":rupiah(total_income),
            "total_sales":"{:,.0f}".format(total_sales),
            "weekly_sales":weekly_sales,
            "weekly_sales_label":weekly_sales_label,
            "weekly_revenue":weekly_revenue,
            "total_items":total_items,
            "total_users":total_users,
            "total_revenue":total_revenue
            })
      else:
         response = HttpResponse(status=302)
         response['Location'] = '/admin/'
         return response
   else:
      response = HttpResponse(status=302)
      response['Location'] = '/admin/'
      return response

def database(request):
   if request.POST.get('type'):
      response = HttpResponse(status=302)
      if request.POST['type'] == "login" and request.POST.get('username') and request.POST.get('password'):
         query = ChatbotUser.objects.filter(username=request.POST['username'])
         if len(query) > 0:
            if sha512(request.POST['password'].encode('utf-8')).hexdigest() == query[0].password:
               request.session['user'] = request.POST['username']
               request.session['session'] = sha512(request.POST['password'].encode('utf-8')).hexdigest()
               response['Location'] = '/dashboard/'
            else:
               response['Location'] = "/admin/?e=i"
         else:
            response['Location'] = '/admin/?e=n'
      elif request.POST['type'] == "admin":
         exit()
      return response
   else:
      raise PermissionDenied()
