from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r"ecoles",          views.EcoleViewSet,          basename="ecole")
router.register(r"santes",          views.CentreSanteViewSet,    basename="sante")
router.register(r"marches",         views.MarcheViewSet,         basename="marche")
router.register(r"transports",      views.TransportViewSet,      basename="transport")
router.register(r"sports",          views.SportViewSet,          basename="sport")
router.register(r"administrations", views.AdministrationViewSet, basename="administration")
router.register(r"securites",       views.SecuriteViewSet,       basename="securite")

urlpatterns = [
    path("",           views.carte,         name="carte"),
    path("login/",     views.login_view,    name="login"),
    path("logout/",    views.logout_view,   name="logout"),
    path("api/",       include(router.urls)),
    path("api/profil/",         views.profil,         name="profil"),
    path("api/stats/",          views.stats,          name="stats"),
    path("api/stats/quartier/", views.stats_quartier, name="stats-quartier"),
    path("api/buffers/",        views.buffers,        name="buffers"),
    path("api/quartiers-list/", views.quartiers_list, name="quartiers-list"),
    path("api/export/<str:couche>/csv/", views.export_csv, name="export-csv"),
]
