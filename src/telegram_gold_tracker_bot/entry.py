from workers import WorkerEntrypoint, Response


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return Response("Gold Tracker Bot is running!")

    async def scheduled(self, controller, env, ctx):
        print("Gold tracker scheduled execution triggered.")
        print(f"Cron expression: {controller.cron}")