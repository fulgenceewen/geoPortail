from rest_framework_gis.serializers import GeoFeatureModelSerializer
from rest_framework_gis.fields import GeometryField
from .models import Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite


class EcoleSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = Ecole
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_ecole", "statut", "effectif",
                  "nb_classes", "etat_infra", "enqueteur", "source",
                  "date_collecte", "observations"]


class CentreSanteSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = CentreSante
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_centre", "statut", "nb_lits",
                  "services", "etat_infra", "enqueteur", "source",
                  "date_collecte", "observations"]


class MarcheSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = Marche
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_marche", "nb_commercants",
                  "produits", "superficie_est", "etat_infra", "enqueteur",
                  "source", "date_collecte", "observations"]


class TransportSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = Transport
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_transport", "etat_voirie",
                  "frequentation", "enqueteur", "source",
                  "date_collecte", "observations"]


class SportSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = Sport
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_sport", "statut", "accessibilite",
                  "etat_infra", "enqueteur", "source",
                  "date_collecte", "observations"]


class AdministrationSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = Administration
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_admin", "services", "etat_infra",
                  "enqueteur", "source", "date_collecte", "observations"]


class SecuriteSerializer(GeoFeatureModelSerializer):
    geom_wgs84 = GeometryField(read_only=True)

    class Meta:
        model = Securite
        geo_field = "geom_wgs84"
        fields = ["id", "uuid", "nom", "type_securite", "zone_couverte",
                  "etat_infra", "enqueteur", "source",
                  "date_collecte", "observations"]
