from django.contrib.gis import admin
from .models import Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite


class InfraAdmin(admin.GISModelAdmin):
    list_display = ["nom", "etat_infra", "enqueteur", "date_collecte"]
    list_filter  = ["etat_infra", "date_collecte"]
    search_fields = ["nom", "enqueteur", "observations"]
    readonly_fields = ["uuid", "cree_le", "modifie_le"]


@admin.register(Ecole)
class EcoleAdmin(InfraAdmin):
    list_display = ["nom", "type_ecole", "statut", "etat_infra", "date_collecte"]
    list_filter  = ["type_ecole", "statut", "etat_infra"]


@admin.register(CentreSante)
class CentreSanteAdmin(InfraAdmin):
    list_display = ["nom", "type_centre", "statut", "etat_infra", "date_collecte"]
    list_filter  = ["type_centre", "statut", "etat_infra"]


@admin.register(Marche)
class MarcheAdmin(InfraAdmin):
    list_display = ["nom", "type_marche", "nb_commercants", "etat_infra", "date_collecte"]
    list_filter  = ["type_marche", "etat_infra"]


@admin.register(Transport)
class TransportAdmin(InfraAdmin):
    list_display = ["nom", "type_transport", "etat_voirie", "frequentation", "date_collecte"]
    list_filter  = ["type_transport", "etat_voirie", "frequentation"]


@admin.register(Sport)
class SportAdmin(InfraAdmin):
    list_display = ["nom", "type_sport", "statut", "accessibilite", "etat_infra", "date_collecte"]
    list_filter  = ["type_sport", "statut", "accessibilite", "etat_infra"]


@admin.register(Administration)
class AdministrationAdmin(InfraAdmin):
    list_display = ["nom", "type_admin", "etat_infra", "date_collecte"]
    list_filter  = ["type_admin", "etat_infra"]


@admin.register(Securite)
class SecuriteAdmin(InfraAdmin):
    list_display = ["nom", "type_securite", "zone_couverte", "etat_infra", "date_collecte"]
    list_filter  = ["type_securite", "etat_infra"]
