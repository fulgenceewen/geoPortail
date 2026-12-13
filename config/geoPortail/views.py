import csv
from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.gis.geos import Polygon
from rest_framework import viewsets, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite
from .serializers import (
    EcoleSerializer, CentreSanteSerializer, MarcheSerializer,
    TransportSerializer, SportSerializer, AdministrationSerializer, SecuriteSerializer,
)


def carte(request):
    """Page principale — carte Leaflet (Grand public, sans login)."""
    return render(request, "geoPortail/carte.html")


def login_view(request):
    """Page de connexion."""
    if request.user.is_authenticated:
        return redirect('carte')
    if request.method == 'POST':
        user = authenticate(request,
                            username=request.POST.get('username'),
                            password=request.POST.get('password'))
        if user:
            login(request, user)
            return redirect(request.POST.get('next') or 'carte')
        return render(request, 'geoPortail/login.html', {'form': {'errors': True}, 'next': request.POST.get('next', '')})
    return render(request, 'geoPortail/login.html', {'next': request.GET.get('next', '')})


def logout_view(request):
    """Déconnexion."""
    logout(request)
    return redirect('carte')


@api_view(['GET'])
def profil(request):
    """Retourne le profil de l'utilisateur connecté pour le frontend."""
    if not request.user.is_authenticated:
        return JsonResponse({'authenticated': False, 'role': 'public'})
    u = request.user
    if u.is_superuser:
        role = 'superadmin'
    elif u.groups.filter(name='administrateur').exists():
        role = 'administrateur'
    elif u.groups.filter(name='agent_mairie').exists():
        role = 'agent'
    else:
        role = 'public'
    return JsonResponse({
        'authenticated': True,
        'username': u.username,
        'role': role,
        'prenom': u.first_name,
        'nom': u.last_name,
    })


class PublicReadAgentWrite(permissions.BasePermission):
    """
    GET  → tout le monde (Grand public).
    POST / PUT / PATCH / DELETE → Agent Mairie ou Administrateur.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(
            request.user and request.user.is_authenticated and (
                request.user.is_staff or
                request.user.groups.filter(name__in=["agent_mairie", "administrateur"]).exists()
            )
        )


class BboxMixin:
    """Filtre optionnel ?bbox=xmin,ymin,xmax,ymax + ?search= + ?quartier="""
    def get_queryset(self):
        qs = super().get_queryset()
        # Filtre spatial bbox
        bbox = self.request.query_params.get("bbox")
        if bbox:
            try:
                xmin, ymin, xmax, ymax = map(float, bbox.split(","))
                poly = Polygon.from_bbox((xmin, ymin, xmax, ymax))
                poly.srid = 4326
                poly.transform(32630)
                qs = qs.filter(geom__within=poly)
            except (ValueError, TypeError):
                pass
        # Recherche par nom
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(nom__icontains=search)
        # Filtre par quartier
        quartier = self.request.query_params.get("quartier")
        if quartier:
            qs = qs.filter(quartier__iexact=quartier)
        return qs


class EcoleViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = Ecole.objects.all()
    serializer_class = EcoleSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_ecole", "statut", "etat_infra"]


class CentreSanteViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = CentreSante.objects.all()
    serializer_class = CentreSanteSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_centre", "statut", "etat_infra"]


class MarcheViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = Marche.objects.all()
    serializer_class = MarcheSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_marche", "etat_infra"]


class TransportViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = Transport.objects.all()
    serializer_class = TransportSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_transport", "etat_voirie", "frequentation"]


class SportViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = Sport.objects.all()
    serializer_class = SportSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_sport", "statut", "etat_infra"]


class AdministrationViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = Administration.objects.all()
    serializer_class = AdministrationSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_admin", "etat_infra"]


class SecuriteViewSet(BboxMixin, viewsets.ModelViewSet):
    queryset = Securite.objects.all()
    serializer_class = SecuriteSerializer
    permission_classes = [PublicReadAgentWrite]
    filterset_fields = ["type_securite", "etat_infra"]


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def quartiers_list(request):
    """Renvoie la liste des quartiers distincts présents dans la base."""
    from .models import Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite
    modeles = [Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite]
    quartiers = set()
    for m in modeles:
        quartiers.update(
            m.objects.exclude(quartier="").values_list("quartier", flat=True).distinct()
        )
    return Response(sorted(quartiers))


def export_csv(request, couche):
    """Export CSV de toutes les infrastructures d'une couche."""
    from .models import MODELES_INFRASTRUCTURE
    model = MODELES_INFRASTRUCTURE.get(couche)
    if not model:
        return HttpResponse("Couche inconnue", status=404)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{couche}_abobo.csv"'
    response.write('﻿')  # BOM UTF-8 pour Excel

    qs = model.objects.all()
    fields = [f.name for f in model._meta.fields if f.name not in ("geom",)]
    writer = csv.writer(response)
    # En-têtes + coordonnées
    writer.writerow(fields + ["longitude", "latitude"])
    for obj in qs:
        row = [getattr(obj, f) for f in fields]
        wgs = obj.geom_wgs84
        row += [round(wgs.x, 6), round(wgs.y, 6)]
        writer.writerow(row)
    return response


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def stats_quartier(request):
    """
    Densité d'équipements par quartier et par couche.
    Répartition population RGPH 2021 : Abobo 72%, Sagbé 26%, Williamsville 2%
    """
    POPULATION_TOTAL = 1_340_083
    POPULATION_QUARTIER = {
        "Abobo":         int(POPULATION_TOTAL * 0.72),
        "Sagbé":         int(POPULATION_TOTAL * 0.26),
        "Williamsville": int(POPULATION_TOTAL * 0.02),
    }

    MODELES = {
        "ecoles":          Ecole,
        "centres_sante":   CentreSante,
        "marches":         Marche,
        "transports":      Transport,
        "sports":          Sport,
        "administrations": Administration,
        "securites":       Securite,
    }

    result = {}
    for q, pop in POPULATION_QUARTIER.items():
        counts = {}
        total_q = 0
        for label, model in MODELES.items():
            n = model.objects.filter(quartier__iexact=q).count()
            counts[label] = n
            total_q += n
        result[q] = {
            "population":        pop,
            "total_equipements": total_q,
            "ratio_pour_1000":   round(total_q / pop * 1000, 3) if pop else 0,
            "detail":            counts,
        }
    return Response(result)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def buffers(request):
    """
    Zones d'influence (buffers) GeoJSON WGS84 :
      500 m autour des écoles, 1000 m autour des centres de santé.
    Calcul en EPSG:32630 (mètres) puis reprojection en 4326.
    """
    from django.contrib.gis.geos import GEOSGeometry
    import json

    features = []

    for ecole in Ecole.objects.all():
        buf = ecole.geom.buffer(500)
        buf_wgs = GEOSGeometry(buf.wkt, srid=32630)
        buf_wgs.transform(4326)
        features.append({
            "type": "Feature",
            "geometry": json.loads(buf_wgs.geojson),
            "properties": {
                "nom":      ecole.nom,
                "type":     "ecole",
                "rayon_m":  500,
                "quartier": ecole.quartier,
            },
        })

    for cs in CentreSante.objects.all():
        buf = cs.geom.buffer(1000)
        buf_wgs = GEOSGeometry(buf.wkt, srid=32630)
        buf_wgs.transform(4326)
        features.append({
            "type": "Feature",
            "geometry": json.loads(buf_wgs.geojson),
            "properties": {
                "nom":      cs.nom,
                "type":     "centre_sante",
                "rayon_m":  1000,
                "quartier": cs.quartier,
            },
        })

    return Response({
        "type":     "FeatureCollection",
        "features": features,
        "meta": {
            "ecoles_bufferises":        Ecole.objects.count(),
            "centres_sante_bufferises": CentreSante.objects.count(),
            "rayon_ecole_m":            500,
            "rayon_sante_m":            1000,
        },
    })


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def stats(request):
    """Tableau de bord : comptage par couche — Agent Mairie et Administrateur."""
    return Response({
        "ecoles":          Ecole.objects.count(),
        "centres_sante":   CentreSante.objects.count(),
        "marches":         Marche.objects.count(),
        "transports":      Transport.objects.count(),
        "sports":          Sport.objects.count(),
        "administrations": Administration.objects.count(),
        "securites":       Securite.objects.count(),
        "total":           sum([
            Ecole.objects.count(), CentreSante.objects.count(),
            Marche.objects.count(), Transport.objects.count(),
            Sport.objects.count(), Administration.objects.count(),
            Securite.objects.count(),
        ]),
    })
