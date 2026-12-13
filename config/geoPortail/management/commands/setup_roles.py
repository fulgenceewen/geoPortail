"""
Commande : python manage.py setup_roles
Crée les groupes Django et leurs permissions selon le diagramme de cas d'utilisation :
  - grand_public  → lecture seule (AllowAny, pas de groupe Django)
  - agent_mairie  → lecture + écriture + import + suppression
  - administrateur → superuser (tous les droits + gestion utilisateurs)
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from geoPortail.models import Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite

MODELES = [Ecole, CentreSante, Marche, Transport, Sport, Administration, Securite]

PERMISSIONS_AGENT = ["view", "add", "change", "delete"]


class Command(BaseCommand):
    help = "Crée les groupes et permissions (agent_mairie, administrateur)"

    def add_arguments(self, parser):
        parser.add_argument("--admin-user",     default="admin",    help="Login du superutilisateur")
        parser.add_argument("--admin-password", default="admin2026", help="Mot de passe du superutilisateur")
        parser.add_argument("--admin-email",    default="",         help="Email du superutilisateur")
        parser.add_argument("--agent-user",     default="agent",    help="Login de l'agent mairie")
        parser.add_argument("--agent-password", default="agent2026", help="Mot de passe de l'agent mairie")

    def handle(self, *args, **options):
        # ── Groupe Agent Mairie ──────────────────────────────────────────────
        agent_group, created = Group.objects.get_or_create(name="agent_mairie")
        if created:
            self.stdout.write("  ✓ Groupe 'agent_mairie' créé")
        else:
            self.stdout.write("  ~ Groupe 'agent_mairie' existe déjà")

        for model in MODELES:
            ct = ContentType.objects.get_for_model(model)
            for action in PERMISSIONS_AGENT:
                codename = f"{action}_{model._meta.model_name}"
                try:
                    perm = Permission.objects.get(content_type=ct, codename=codename)
                    agent_group.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass

        self.stdout.write(f"  ✓ Permissions agent_mairie : {agent_group.permissions.count()} droits")

        # ── Groupe Administrateur (superuser) ────────────────────────────────
        admin_group, created = Group.objects.get_or_create(name="administrateur")
        if created:
            self.stdout.write("  ✓ Groupe 'administrateur' créé")

        # ── Compte superutilisateur ──────────────────────────────────────────
        admin_login = options["admin_user"]
        if not User.objects.filter(username=admin_login).exists():
            User.objects.create_superuser(
                username=admin_login,
                email=options["admin_email"],
                password=options["admin_password"],
            )
            self.stdout.write(self.style.SUCCESS(
                f"  ✓ Superutilisateur '{admin_login}' créé (mdp: {options['admin_password']})"
            ))
        else:
            self.stdout.write(f"  ~ Superutilisateur '{admin_login}' existe déjà")

        # ── Compte Agent Mairie ──────────────────────────────────────────────
        agent_login = options["agent_user"]
        if not User.objects.filter(username=agent_login).exists():
            agent = User.objects.create_user(
                username=agent_login,
                password=options["agent_password"],
                is_staff=True,
            )
            agent.groups.add(agent_group)
            self.stdout.write(self.style.SUCCESS(
                f"  ✓ Agent '{agent_login}' créé (mdp: {options['agent_password']})"
            ))
        else:
            self.stdout.write(f"  ~ Agent '{agent_login}' existe déjà")

        self.stdout.write(self.style.SUCCESS("\n✅ Rôles configurés avec succès"))
        self.stdout.write("\n  Connexion :")
        self.stdout.write(f"    Administrateur : {options['admin_user']} / {options['admin_password']}")
        self.stdout.write(f"    Agent Mairie   : {options['agent_user']} / {options['agent_password']}")
        self.stdout.write("    Grand public   : aucune authentification requise")
