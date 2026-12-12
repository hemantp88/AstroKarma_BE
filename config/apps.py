from django.contrib.admin.apps import AdminConfig


class AstroKarmaAdminConfig(AdminConfig):
    default_site = "config.admin.AstroKarmaAdminSite"
