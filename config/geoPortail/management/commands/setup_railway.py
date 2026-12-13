import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission


class Command(BaseCommand):
    help = 'Initialise les utilisateurs et roles sur Railway'

    def handle(self, *args, **options):
        # Groupes et permissions
        roles = {
            'Administrateur': [
                'add_ecole', 'change_ecole', 'delete_ecole',
                'add_centresante', 'change_centresante', 'delete_centresante',
                'add_marche', 'change_marche', 'delete_marche',
                'add_transport', 'change_transport', 'delete_transport',
                'add_sport', 'change_sport', 'delete_sport',
                'add_administration', 'change_administration', 'delete_administration',
                'add_securite', 'change_securite', 'delete_securite',
            ],
            'Agent Mairie': [
                'add_ecole', 'change_ecole',
                'add_centresante', 'change_centresante',
                'add_marche', 'change_marche',
                'add_transport', 'change_transport',
                'add_sport', 'change_sport',
                'add_administration', 'change_administration',
                'add_securite', 'change_securite',
            ],
        }

        for group_name, codenames in roles.items():
            group, _ = Group.objects.get_or_create(name=group_name)
            for codename in codenames:
                try:
                    perm = Permission.objects.get(codename=codename)
                    group.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass
            self.stdout.write(f'  Groupe "{group_name}" configure')

        # Utilisateurs — mots de passe via variables d'environnement Railway
        comptes = [
            {
                'username': 'admin',
                'password': os.environ.get('SUPERADMIN_PASSWORD', ''),
                'is_superuser': True,
                'is_staff': True,
                'group': None,
            },
            {
                'username': 'administrateur',
                'password': os.environ.get('ADMIN_PASSWORD', ''),
                'is_superuser': False,
                'is_staff': True,
                'group': 'Administrateur',
            },
            {
                'username': 'agent',
                'password': os.environ.get('AGENT_PASSWORD', ''),
                'is_superuser': False,
                'is_staff': False,
                'group': 'Agent Mairie',
            },
        ]

        for u in comptes:
            if not u['password']:
                self.stdout.write(self.style.WARNING(
                    f'  ATTENTION: mot de passe manquant pour {u["username"]} '
                    f'(variable env non definie)'
                ))
                continue
            user, created = User.objects.get_or_create(username=u['username'])
            user.set_password(u['password'])
            user.is_superuser = u['is_superuser']
            user.is_staff = u['is_staff']
            user.save()
            if u['group']:
                group = Group.objects.get(name=u['group'])
                user.groups.set([group])
            statut = 'cree' if created else 'mis a jour'
            self.stdout.write(f'  Utilisateur "{u["username"]}" {statut}')

        self.stdout.write(self.style.SUCCESS('Setup Railway termine avec succes.'))
