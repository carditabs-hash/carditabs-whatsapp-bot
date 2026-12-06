# Render par gunicorn ye file apne aap padhta hai (start command: gunicorn app:app).
# AI (Gemini) kabhi 20-30 sec leta hai; default 30 sec timeout par worker kat jata tha.
timeout = 90
graceful_timeout = 30
# Ek visitor ka AI jawab aate waqt doosre visitor / WhatsApp webhook line mein na atkein
worker_class = "gthread"
threads = 8

def on_starting(server):
    print(f"GUNICORN timeout={server.cfg.timeout}s threads={server.cfg.threads}", flush=True)
