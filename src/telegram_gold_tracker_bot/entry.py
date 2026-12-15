
import json
from urllib.parse import urlparse

from workers import WorkerEntrypoint, Response, fetch


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path

        if path == "/telegram-test":
            if request.method != "POST":
                return Response("Use POST", status=405)

            token = self.env.TELEGRAM_BOT_TOKEN
            chat_id = self.env.TELEGRAM_CHAT_ID

            response = await fetch(
                f"https://api.telegram.org/bot{token}/sendMessage",
                method="POST",
                headers={"Content-Type": "application/json"},
                body=json.dumps({
                    "chat_id": chat_id,
                    "text": (
                        "🎉 Hello from Agra Gold Tracker!\n\n"
                        "Your Telegram bot is successfully "
                        "connected to Cloudflare Workers."
                    ),
                }),
            )

            result = await response.json()

            if not result.get("ok"):
                return Response.json(
                    {"error": result.get("description", "Telegram API error")},
                    status=502,
                )

            return Response.json({"status": "Message sent successfully!"})

        return Response("Gold Tracker Bot is running!")

    async def scheduled(self, controller, env, ctx):
        print("Gold tracker scheduled execution triggered.")
