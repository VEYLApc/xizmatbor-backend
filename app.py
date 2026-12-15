"""
Render uchun kichik "ko'prik" fayl.

Render'dagi Start Command `gunicorn app:app` bo'lsa, shu fayl uni
Django'ning haqiqiy kirish nuqtasi (config/wsgi.py) ga ulab beradi.

Bu faylni manage.py bilan BIR XIL papkaga (repo ildiziga) qo'ying.
"""

from config.wsgi import application as app  # noqa: F401
