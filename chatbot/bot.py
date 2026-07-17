import asyncio
import datetime
import json

from asgiref.sync import sync_to_async
from telegram import Update
from telegram.ext import (
   Application,
   CommandHandler,
   ContextTypes,
   MessageHandler,
   filters,
)

from .config import load_config, rupiah, today_unix
from .models import ChatbotCart, ChatbotSale, ChatbotUser


def _ensure_cart(chat_id):
   """Create an empty cart row on first contact. Returns the stored items JSON, if any."""
   query = ChatbotCart.objects.filter(username=chat_id)
   if len(query) == 0:
      ChatbotCart(username=chat_id, items=[]).save()
      return None
   return query[0].items


ensure_cart = sync_to_async(_ensure_cart)


def config(context):
   return context.bot_data["config"]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   await update.message.reply_text(
      f"Hi! Welcome to {config(context).SERVICE_NAME}.\n\
      Type /store to check our marketplace\n\
      Type /stock to check our products stocks\n\
      Type /socmed to check our social media\n\
      Type /contact to contact us\n\
      Type /order to order our product\n\
      Type /cart to view your shopping cart\n\
      Type /clearcart to empty your shopping cart\n\
      Type /checkout to checkout yout shopping cart")


async def help(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   await update.message.reply_text("""Available Commands :-
   /store - To check our marketplace
   /stock - To check our products stocks
   /socmed - To check our social media
   /contact - To contact us
   /order - To order our product
   /cart - To view your shopping cart
   /clearcart - To empty your shopping cart
   /checkout - To checkout yout shopping cart""")


async def store(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   marketplace_list = config(context).marketplace_list
   store_text = "Checkout our marketplace!"
   for i in range(len(marketplace_list)):
      store_text += f"\n\n{marketplace_list[i][0]}\n{marketplace_list[i][1]}\n{marketplace_list[i][2]}"
   await update.message.reply_text(store_text)


@sync_to_async
def _fetch_stock():
   return json.loads(ChatbotUser.objects.get(username="admin").items_json)


async def stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   item_stock = await _fetch_stock()
   stock_text = "Here is the list of our current items availability"
   for i in range(len(item_stock)):
      stock_text += f"\n{item_stock[i][0]}: {item_stock[i][1]}"
   await update.message.reply_text(stock_text)


async def socmed(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   socmed_list = config(context).socmed_list
   socmed_text = ""
   for i in range(len(socmed_list)):
      socmed_text += f"\n{socmed_list[i][0]}: {socmed_list[i][1]}"
   await update.message.reply_text(socmed_text)


async def contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   contact_list = config(context).contact_list
   contact_text = ""
   for i in range(len(contact_list)):
      contact_text += f"\n{contact_list[i][0]}: {contact_list[i][1]}"
   await update.message.reply_text(contact_text)


async def order(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   item_list = config(context).item_list
   await update.message.reply_text("Which product do you want to order?")
   order_text = ""
   for i in range(len(item_list)):
      order_text += f"\n{str(i+1)}. {item_list[i][0]} ---> {rupiah(item_list[i][2])}"
   await update.message.reply_text(order_text)
   order_text2 = ""
   for i in range(len(item_list)):
      order_text2 += f"\nType /buy {str(i+1)} to add {item_list[i][0]} to your cart."
   await update.message.reply_text(order_text2)


def _add_to_cart(chat_id, item):
   updatecart = ChatbotCart.objects.get(username=chat_id)
   jsoncart = json.loads(updatecart.items)
   if len(jsoncart) == 0:
      jsoncart.append([item[3], item[0], 1, item[2]])
   else:
      existing_selected_item = [0, 0]
      for i in range(len(jsoncart)):
         if jsoncart[i][0] == item[3]:
            existing_selected_item[0] += 1
            existing_selected_item[1] = i
      if existing_selected_item[0] > 0:
         jsoncart[existing_selected_item[1]][2] += 1
      else:
         jsoncart.append([item[3], item[0], 1, item[2]])
   updatecart.items = json.dumps(jsoncart)
   updatecart.save()


add_to_cart = sync_to_async(_add_to_cart)


async def buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await ensure_cart(update.message.chat_id)
   item_list = config(context).item_list
   try:
      item = item_list[int(context.args[0]) - 1]
      if item[1] <= 0:
         await update.message.reply_text(str(item[0])+"is currently out of stock.\n\
      We are sure we are going to restock.\n\
      Please be patient.")
      else:
         await add_to_cart(update.message.chat_id, item)
         await update.message.reply_text(f"{item[0]} added to your cart.")
   except Exception:
      buy_error = ""
      for i in range(len(item_list)):
         buy_error += f"\nType /buy {str(i+1)} to order {item_list[i][0]}."
      await update.message.reply_text(buy_error)


def _summarise(carts):
   output = ""
   total_price = 0
   total_items = 0
   for i in range(len(carts)):
      output += f"{carts[i][1]} x {carts[i][2]} per {rupiah(carts[i][3])} = {rupiah(carts[i][2]*carts[i][3])}\n"
      total_price += carts[i][2]*carts[i][3]
      total_items += carts[i][2]
   output += f"Subtotal ({total_items} item{'s' if total_items > 1 else ''}): {rupiah(total_price)}"
   return output, total_price, total_items


async def cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
   items = await ensure_cart(update.message.chat_id)
   if items is None or len(json.loads(items)) == 0:
      output = "Your cart is empty, use /order to buy something."
   else:
      output, _, _ = _summarise(json.loads(items))
   await update.message.reply_text(output)


@sync_to_async
def _clear_cart(chat_id):
   emptycart = ChatbotCart.objects.get(username=chat_id)
   emptycart.items = json.dumps([])
   emptycart.save()


async def clearcart(update: Update, context: ContextTypes.DEFAULT_TYPE):
   items = await ensure_cart(update.message.chat_id)
   if items is None or len(json.loads(items)) == 0:
      output = "Your cart is already empty."
   else:
      await _clear_cart(update.message.chat_id)
      output = "Your cart is cleared."
   await update.message.reply_text(output)


@sync_to_async
def _record_sale(chat_id, carts):
   """Persist the sale, decrement stock, and return the admin notify targets."""
   data_stock = ChatbotUser.objects.get(username="admin")
   ChatbotSale(username=chat_id, sales=json.dumps(carts), date=today_unix()).save()
   item_stock = json.loads(data_stock.items_json)
   for i in range(len(carts)):
      for j in range(len(item_stock)):
         if carts[i][0] == item_stock[j][3]:
            item_stock[j][1] -= carts[i][2]
   data_stock.items_json = json.dumps(item_stock)
   data_stock.save()
   return json.loads(data_stock.notify_id)


async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
   items = await ensure_cart(update.message.chat_id)
   if items is None or len(json.loads(items)) == 0:
      await update.message.reply_text("Your cart is empty, use /order to buy something.")
      return

   carts = json.loads(items)
   summary, _, _ = _summarise(carts)
   output = f"Order Summary\n{summary}\n"
   notify_message = (
      f"There is a new checkout from user {update.message.chat_id}\n"
      f"{datetime.datetime.now()} {datetime.datetime.now().strftime('%z')}\n"
      f"{summary}\n"
   )
   output += "\nHere are the payment methods that you can choose"
   for method in config(context).payment_method:
      output += f"\n{method[0]} ---> {method[1]}"
   output += "\n\nDon't forget to send your payment proof for us to confirm.\nDon't hesitate to contact us through /contact if you have any questions."
   await update.message.reply_text(output)

   notify_target = await _record_sale(update.message.chat_id, carts)
   for target in notify_target:
      await context.bot.send_message(chat_id=target, text=notify_message)

   await update.message.reply_text("Proccessing your purchase . . .")
   await asyncio.sleep(5)
   await _clear_cart(update.message.chat_id)
   await update.message.reply_text("Payment has been confirmed. Thankyou for ordering!")


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
   await update.message.reply_text(
      "Sorry '%s' is not a valid command\nType /help to check available commands" % update.message.text)


def build_application():
   cfg = load_config()
   application = Application.builder().token(cfg.TELEGRAM_API_TOKEN).build()
   application.bot_data["config"] = cfg

   for name, handler in (
      ("start", start),
      ("help", help),
      ("store", store),
      ("stock", stock),
      ("socmed", socmed),
      ("contact", contact),
      ("order", order),
      ("buy", buy),
      ("cart", cart),
      ("clearcart", clearcart),
      ("checkout", checkout),
   ):
      application.add_handler(CommandHandler(name, handler))
   application.add_handler(MessageHandler(filters.TEXT, unknown))
   application.add_handler(MessageHandler(filters.COMMAND, unknown))
   return application
