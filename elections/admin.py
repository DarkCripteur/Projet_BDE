from django.contrib import admin

from .models import Election, InscriptionElectorale

admin.site.register(Election)
admin.site.register(InscriptionElectorale)