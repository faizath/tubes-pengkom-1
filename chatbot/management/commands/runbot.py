from django.core.management.base import BaseCommand, CommandError

from chatbot.bot import build_application
from chatbot.models import ChatbotUser


class Command(BaseCommand):
   help = "Run the Telegram bot poller. Runs as its own process, separate from the web server."

   def handle(self, *args, **options):
      if not ChatbotUser.objects.filter(username="admin").exists():
         raise CommandError(
            "No 'admin' ChatbotUser row found. Create one (with a telegram_token) before starting the bot."
         )

      application = build_application()
      self.stdout.write(self.style.SUCCESS("Starting Telegram polling. Press Ctrl-C to stop."))
      application.run_polling()
