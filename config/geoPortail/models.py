"""
models.py — Cartographie des infrastructures socio-économiques d'Abobo
Projet : WebSIG Abobo (Django + GeoDjango + PostGIS)

Les 7 modèles reprennent exactement les 7 couches de collecte du GeoPackage
(abobo_collecte.gpkg) afin que l'import QField -> PostGIS soit direct.

SCR de stockage : EPSG:32630 (UTM 30N, SCR de la collecte terrain).
Leaflet attend de l'EPSG:4326 : la reprojection se fait à la sérialisation
(voir `geom_wgs84` ci-dessous et GeoFeatureModelSerializer côté DRF).
"""
import uuid

from django.contrib.gis.db import models
from django.contrib.gis.geos import GEOSGeometry  # noqa: F401  (utile pour les imports)

SRID_COLLECTE = 32630   # UTM Zone 30N — terrain / GeoPackage
SRID_WEB = 4326         # WGS84 — Leaflet / GeoJSON


# ─────────────────────────────────────────────────────────────────────────────
# Listes de choix (identiques aux menus déroulants QField / ValueMap)
# ─────────────────────────────────────────────────────────────────────────────
class EtatInfra(models.TextChoices):
    BON          = "bon", "Bon"
    BON_ETAT     = "bon état", "Bon état"          # valeur terrain QField
    DEGRADE      = "dégradé", "Dégradé"
    TRES_DEGRADE = "très dégradé", "Très dégradé"


class EtatMarche(models.TextChoices):
    AMENAGE      = "aménagé", "Aménagé"
    SEMI_AMENAGE = "semi-aménagé", "Semi-aménagé"
    NON_AMENAGE  = "non aménagé", "Non aménagé"
    BON          = "bon", "Bon"                    # valeur terrain QField


class StatutEcole(models.TextChoices):
    PUBLIC        = "public", "Public"
    PRIVE         = "privé", "Privé"
    COMMUNAUTAIRE = "communautaire", "Communautaire"


# ─────────────────────────────────────────────────────────────────────────────
# Modèle abstrait : champs communs aux 7 couches
# ─────────────────────────────────────────────────────────────────────────────
class InfrastructureBase(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    nom = models.CharField("Nom", max_length=150)
    geom = models.PointField("Localisation", srid=SRID_COLLECTE, spatial_index=True)

    # Localisation administrative
    quartier = models.CharField("Quartier", max_length=100, blank=True, db_index=True)

    # Métadonnées de collecte
    enqueteur = models.CharField("Enquêteur", max_length=100, blank=True)
    source = models.CharField("Source", max_length=100, blank=True)
    date_collecte = models.DateField("Date de collecte", null=True, blank=True)
    observations = models.TextField("Observations", max_length=500, blank=True)

    # Traçabilité côté application
    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["nom"]

    def __str__(self):
        return self.nom

    @property
    def geom_wgs84(self):
        """Géométrie reprojetée en EPSG:4326 pour Leaflet."""
        return self.geom.transform(SRID_WEB, clone=True)


# ─────────────────────────────────────────────────────────────────────────────
# 1. École
# ─────────────────────────────────────────────────────────────────────────────
class Ecole(InfrastructureBase):
    class TypeEcole(models.TextChoices):
        MATERNELLE        = "maternelle", "Maternelle"
        PRIMAIRE          = "primaire", "Primaire"
        SECONDAIRE        = "secondaire", "Secondaire"
        LYCEE             = "lycée", "Lycée"
        PRIMAIRE_SECONDAIRE = "primaire et secondaire", "Primaire et secondaire"  # valeur terrain

    type_ecole = models.CharField("Type d'école", max_length=30, choices=TypeEcole.choices)
    statut = models.CharField("Statut", max_length=20, choices=StatutEcole.choices)
    effectif = models.PositiveIntegerField("Effectif", null=True, blank=True)
    nb_classes = models.PositiveIntegerField("Nombre de classes", null=True, blank=True)
    etat_infra = models.CharField("État des infrastructures", max_length=20,
                                  choices=EtatInfra.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "École"
        verbose_name_plural = "Écoles"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Centre de santé
# ─────────────────────────────────────────────────────────────────────────────
class CentreSante(InfrastructureBase):
    class TypeCentre(models.TextChoices):
        HOPITAL      = "hôpital", "Hôpital"
        CSU          = "CSU", "Centre de santé urbain (CSU)"
        DISPENSAIRE  = "dispensaire", "Dispensaire"
        MATERNITE    = "maternité", "Maternité"
        CLINIQUE     = "clinique privée", "Clinique privée"
        PHARMACIE    = "pharmacie", "Pharmacie"               # valeur terrain
        CENTRE_SANTE = "centre de santé", "Centre de santé"   # valeur terrain

    class StatutSante(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVE  = "privé", "Privé"
        ONG    = "ONG", "ONG"
        ACTIF  = "actif", "Actif"                             # valeur terrain

    type_centre = models.CharField("Type de centre", max_length=30, choices=TypeCentre.choices)
    statut = models.CharField("Statut", max_length=20, choices=StatutSante.choices)
    nb_lits = models.PositiveIntegerField("Nombre de lits", null=True, blank=True)
    services = models.CharField("Services", max_length=200, blank=True)
    etat_infra = models.CharField("État des infrastructures", max_length=20,
                                  choices=EtatInfra.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "Centre de santé"
        verbose_name_plural = "Centres de santé"


# ─────────────────────────────────────────────────────────────────────────────
# 3. Marché
# ─────────────────────────────────────────────────────────────────────────────
class Marche(InfrastructureBase):
    class TypeMarche(models.TextChoices):
        FORMEL   = "formel", "Formel"
        INFORMEL = "informel", "Informel"
        COMMERCE = "commerce", "Commerce"    # valeur terrain

    type_marche = models.CharField("Type de marché", max_length=30, choices=TypeMarche.choices)
    nb_commercants = models.PositiveIntegerField("Nombre de commerçants", null=True, blank=True)
    produits = models.CharField("Produits vendus", max_length=200, blank=True)
    superficie_est = models.CharField(
        "Superficie estimée", max_length=50, blank=True
    )  # champ libre : terrain saisit des dimensions brutes (ex: "15×10")
    etat_infra = models.CharField("État d'aménagement", max_length=20,
                                  choices=EtatMarche.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "Marché"
        verbose_name_plural = "Marchés"


# ─────────────────────────────────────────────────────────────────────────────
# 4. Transport
# ─────────────────────────────────────────────────────────────────────────────
class Transport(InfrastructureBase):
    class TypeTransport(models.TextChoices):
        GARE = "gare routière", "Gare routière"
        ARRET = "arrêt de bus", "Arrêt de bus"
        AXE = "axe principal", "Axe principal"
        VOIRIE = "voirie", "Voirie"

    class EtatVoirie(models.TextChoices):
        GOUDRONNE = "goudronné", "Goudronné"
        SEMI      = "semi-goudronné", "Semi-goudronné"
        LATERITE  = "latérite", "Latérite"
        DEGRADE   = "dégradé", "Dégradé"
        ENDOMMAGE = "endommagé", "Endommagé"    # valeur terrain

    class Frequentation(models.TextChoices):
        FAIBLE = "faible", "Faible"
        MOYENNE = "moyenne", "Moyenne"
        ELEVEE = "élevée", "Élevée"

    type_transport = models.CharField("Type de transport", max_length=30,
                                      choices=TypeTransport.choices)
    etat_voirie = models.CharField("État de la voirie", max_length=30,
                                   choices=EtatVoirie.choices, blank=True)
    frequentation = models.CharField("Fréquentation", max_length=20,
                                     choices=Frequentation.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "Infrastructure de transport"
        verbose_name_plural = "Infrastructures de transport"


# ─────────────────────────────────────────────────────────────────────────────
# 5. Sport et loisirs
# ─────────────────────────────────────────────────────────────────────────────
class Sport(InfrastructureBase):
    class TypeSport(models.TextChoices):
        TERRAIN = "terrain de sport", "Terrain de sport"
        FOOT    = "terrain de foot", "Terrain de football"  # valeur terrain
        AIRE    = "aire de jeux", "Aire de jeux"
        STADE   = "stade", "Stade"

    class StatutSport(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVE = "privé", "Privé"
        SCOLAIRE = "scolaire", "Scolaire"

    class Accessibilite(models.TextChoices):
        LIBRE = "libre", "Libre"
        PAYANT = "payant", "Payant"
        RESERVE = "réservé", "Réservé"

    type_sport = models.CharField("Type d'équipement", max_length=30, choices=TypeSport.choices)
    statut = models.CharField("Statut", max_length=20, choices=StatutSport.choices)
    accessibilite = models.CharField("Accessibilité", max_length=20,
                                     choices=Accessibilite.choices, blank=True)
    etat_infra = models.CharField("État des infrastructures", max_length=20,
                                  choices=EtatInfra.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "Équipement sportif"
        verbose_name_plural = "Équipements sportifs"


# ─────────────────────────────────────────────────────────────────────────────
# 6. Administration
# ─────────────────────────────────────────────────────────────────────────────
class Administration(InfrastructureBase):
    class TypeAdmin(models.TextChoices):
        MAIRIE = "mairie", "Mairie"
        SOUS_PREFECTURE = "sous-préfecture", "Sous-préfecture"
        SERVICE_PUBLIC = "service public", "Service public"
        TRIBUNAL = "tribunal", "Tribunal"
        AUTRE = "autre", "Autre"

    type_admin = models.CharField("Type d'administration", max_length=50,
                                  choices=TypeAdmin.choices)
    services = models.CharField("Services", max_length=200, blank=True)
    etat_infra = models.CharField("État des infrastructures", max_length=20,
                                  choices=EtatInfra.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "Administration"
        verbose_name_plural = "Administrations"


# ─────────────────────────────────────────────────────────────────────────────
# 7. Sécurité
# ─────────────────────────────────────────────────────────────────────────────
class Securite(InfrastructureBase):
    class TypeSecurite(models.TextChoices):
        POLICE       = "commissariat de police", "Commissariat de police"
        GENDARMERIE  = "gendarmerie nationale", "Gendarmerie nationale"   # valeur terrain
        POSTE_SECU   = "poste de sécurité", "Poste de sécurité"
        MILITAIRE    = "poste militaire", "Poste militaire"

    type_securite = models.CharField("Type de structure", max_length=50,
                                     choices=TypeSecurite.choices)
    zone_couverte = models.CharField("Zone couverte", max_length=150, blank=True)
    etat_infra = models.CharField("État des infrastructures", max_length=20,
                                  choices=EtatInfra.choices, blank=True)

    class Meta(InfrastructureBase.Meta):
        verbose_name = "Structure de sécurité"
        verbose_name_plural = "Structures de sécurité"


# Registre pratique pour les vues / serializers / import générique
MODELES_INFRASTRUCTURE = {
    "ecole": Ecole,
    "centre_sante": CentreSante,
    "marche": Marche,
    "transport": Transport,
    "sport": Sport,
    "administration": Administration,
    "securite": Securite,
} 