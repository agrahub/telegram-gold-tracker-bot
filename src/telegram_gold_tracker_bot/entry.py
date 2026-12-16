from datetime import UTC
from urllib.parse import urlparse

from workers import Response, WorkerEntrypoint

from .services.notifications import (
    send_gold_update,
    send_welcome_message,
)
from .services.price_collector import collect_gold_price
from .services.scheduler import process_notifications
from .services.telegram import send_message
from .storage.prices import get_latest_price, get_price_history
from .storage.users import (
    ALLOWED_INTERVALS,
    get_all_users,
    register_user,
    set_user_interval,
    update_user,
)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path

        # Telegram webhook
        if path == "/telegram-webhook":
            if request.method != "POST":
                return Response("Use POST", status=405)

            try:
                update = await request.json()

                message = update.get("message", {})
                chat = message.get("chat", {})
                chat_id = chat.get("id")
                text = message.get("text", "").strip()

                if not chat_id:
                    return Response("No chat ID found", status=400)

                if text == "/start":
                    user, is_new_user = await register_user(
                        self.env.GOLD_TRACKER_KV,
                        chat_id,
                    )

                    await update_user(
                        self.env.GOLD_TRACKER_KV,
                        chat_id,
                        {"monitoring_enabled": True},
                    )

                    if is_new_user:
                        await send_welcome_message(self.env, chat_id)
                    else:
                        await send_message(
                            self.env.TELEGRAM_BOT_TOKEN,
                            chat_id,
                            "👋 Welcome back to Agra Gold Tracker!\n\n"
                            "Your gold tracking preferences are saved.",
                        )

                    observation = await get_latest_price(self.env.GOLD_TRACKER_KV)

                    if observation is not None:
                        gold_result = await send_gold_update(
                            self.env,
                            chat_id,
                        )

                        gold_price_sent = True
                        price_per_gram = gold_result["price_per_gram"]

                    else:
                        await send_message(
                            self.env.TELEGRAM_BOT_TOKEN,
                            chat_id,
                            "⏳ Your gold tracker is ready!\n\n"
                            "We're preparing the latest gold price. "
                            "Please check back shortly.",
                        )

                        gold_price_sent = False
                        price_per_gram = None

                    return Response.from_json(
                        {
                            "status": "success",
                            "user_registered": is_new_user,
                            "monitoring_enabled": True,
                            "gold_price_sent": gold_price_sent,
                            "price_per_gram": price_per_gram,
                        }
                    )

                elif text == "/stop":
                    user = await register_user(
                        self.env.GOLD_TRACKER_KV,
                        chat_id,
                    )

                    await update_user(
                        self.env.GOLD_TRACKER_KV,
                        chat_id,
                        {"monitoring_enabled": False},
                    )

                    await send_message(
                        self.env.TELEGRAM_BOT_TOKEN,
                        chat_id,
                        "🔕 Gold price notifications have been stopped.\n\n"
                        "You can restart them anytime with /start.",
                    )

                    return Response.from_json(
                        {
                            "status": "success",
                            "monitoring_enabled": False,
                        }
                    )

                elif text.startswith("/interval"):
                    parts = text.split()

                    allowed_intervals = ", ".join(
                        str(interval) for interval in ALLOWED_INTERVALS
                    )

                    if len(parts) != 2 or not parts[1].isdigit():
                        await send_message(
                            self.env.TELEGRAM_BOT_TOKEN,
                            chat_id,
                            "Please choose a valid interval:\n\n"
                            f"{allowed_intervals} minutes.\n\n"
                            "Example: /interval 15",
                        )

                        return Response.from_json({"status": "invalid_interval"})

                    minutes = int(parts[1])

                    try:
                        user = await register_user(
                            self.env.GOLD_TRACKER_KV,
                            chat_id,
                        )

                        user = await set_user_interval(
                            self.env.GOLD_TRACKER_KV,
                            chat_id,
                            minutes,
                        )

                        await send_message(
                            self.env.TELEGRAM_BOT_TOKEN,
                            chat_id,
                            f"⏱ Your notification interval is now {minutes} minutes.",
                        )

                        return Response.from_json(
                            {
                                "status": "success",
                                "interval_minutes": user["interval_minutes"],
                            }
                        )

                    except ValueError:
                        chosen_interval = parts[1] if len(parts) > 1 else "unknown"

                        await send_message(
                            self.env.TELEGRAM_BOT_TOKEN,
                            chat_id,
                            f"❌ Invalid interval: {chosen_interval} minutes.\n\n"
                            f"Please choose one of these options: "
                            f"{allowed_intervals} minutes.",
                        )

                        return Response.from_json(
                            {
                                "status": "invalid_interval",
                                "requested_interval": chosen_interval,
                            }
                        )

                return Response.from_json(
                    {
                        "status": "ignored",
                        "message": "No supported command received.",
                    }
                )

            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "status": "error",
                        "message": str(error),
                    },
                    status=500,
                )

        # Gold API test endpoint
        if path == "/gold-price":
            from .services.gold import fetch_gold_price

            try:
                data = await fetch_gold_price(self.env.GOLDAPI_API_KEY)

                return Response.from_json(
                    {
                        "symbol": data["symbol"],
                        "currency": data["currency"],
                        "karat": data["karat"],
                        "price_per_gram": data["gram"],
                        "price_per_ounce": data["price"],
                        "updated_at": data["updatedAt"],
                    }
                )
            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "error": str(error),
                    },
                    status=502,
                )

        # Latest cached gold price from KV
        if path == "/latest-price":
            try:
                observation = await get_latest_price(self.env.GOLD_TRACKER_KV)

                if observation is None:
                    return Response.from_json(
                        {
                            "status": "empty",
                            "message": "No gold price has been collected yet.",
                        },
                        status=404,
                    )

                data = observation["data"]

                return Response.from_json(
                    {
                        "status": "success",
                        "symbol": data["symbol"],
                        "currency": data["currency"],
                        "karat": data["karat"],
                        "price_per_gram": data["gram"],
                        "updated_at": data["updatedAt"],
                        "collected_at": observation["collected_at"],
                    }
                )

            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "status": "error",
                        "message": str(error),
                    },
                    status=500,
                )

        # Cached gold price history from KV
        if path == "/price-history":
            try:
                history = await get_price_history(self.env.GOLD_TRACKER_KV)

                return Response.from_json(
                    {
                        "status": "success",
                        "count": len(history),
                        "history": history,
                    }
                )

            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "status": "error",
                        "message": str(error),
                    },
                    status=500,
                )

        # Existing manual Telegram price test
        if path == "/telegram-price":
            if request.method != "POST":
                return Response("Use POST", status=405)

            try:
                result = await send_gold_update(
                    self.env,
                    self.env.TELEGRAM_CHAT_ID,
                )

                return Response.from_json(
                    {
                        "status": "Gold price sent successfully!",
                        "price_per_gram": result["price_per_gram"],
                        "updated_at": result["updated_at"],
                    }
                )
            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "error": str(error),
                    },
                    status=502,
                )

        # KV connectivity test
        if path == "/kv-test":
            kv = self.env.GOLD_TRACKER_KV
            test_key = "test:connection"
            test_value = "Gold Tracker KV is working!"

            try:
                await kv.put(test_key, test_value)
                stored_value = await kv.get(test_key)
                await kv.delete(test_key)

                return Response.from_json(
                    {
                        "write": "success",
                        "read": "success" if stored_value == test_value else "failed",
                        "delete": "success",
                        "stored_value": stored_value,
                    }
                )

            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "status": "error",
                        "message": str(error),
                    },
                    status=500,
                )

        if path == "/notifications-test":
            try:
                result = await process_notifications(self.env)

                return Response.from_json(
                    {
                        "status": "success",
                        **result,
                    }
                )

            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "status": "error",
                        "message": str(error),
                    },
                    status=500,
                )

        # Scheduler test
        if path == "/scheduler-test":
            from datetime import datetime

            from .services.scheduler import is_notification_due

            now = datetime.now(UTC)

            test_users = {
                "monitoring_disabled": {
                    "monitoring_enabled": False,
                    "interval_minutes": 15,
                    "last_sent_at": None,
                },
                "first_notification": {
                    "monitoring_enabled": True,
                    "interval_minutes": 15,
                    "last_sent_at": None,
                },
                "interval_not_elapsed": {
                    "monitoring_enabled": True,
                    "interval_minutes": 15,
                    "last_sent_at": now.isoformat(),
                },
            }

            results = {
                name: is_notification_due(user, now)
                for name, user in test_users.items()
            }

            return Response.from_json(
                {
                    "status": "success",
                    "results": results,
                }
            )

        # Users list test
        if path == "/users-test":
            try:
                users = await get_all_users(self.env.GOLD_TRACKER_KV)

                return Response.from_json(
                    {
                        "status": "success",
                        "count": len(users),
                        "users": users,
                    }
                )

            except Exception as error:  # noqa: BLE001
                return Response.from_json(
                    {
                        "status": "error",
                        "message": str(error),
                    },
                    status=500,
                )

        # Deployment version and commit information
        if path == "/version":
            return Response.from_json(
                {
                    "status": "success",
                    "version": self.env.RELEASE_VERSION,
                    "commit": self.env.GIT_COMMIT_SHA,
                    "environment": "production",
                }
            )

        return Response("Gold Tracker Bot is running!")

    async def scheduled(self, controller, env, ctx):
        print("CRON EVENT RECEIVED")
        try:
            result = await collect_gold_price(self.env)

            print(
                "Gold price collected successfully: "
                f"Rp{result['price_per_gram']:,.0f}/gram "
                f"| Updated: {result['updated_at']} "
                f"| Collected: {result['collected_at']}"
            )

        except Exception as error:
            print(f"Gold price collection failed: {error}")
            raise

        try:
            notification_result = await process_notifications(self.env)
            print(f"Notification processing: {notification_result}")

        except Exception as error:
            print(f"Notification processing failed: {error}")
            raise
