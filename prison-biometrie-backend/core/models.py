# ================================
# STANDARD LIBRARY
# ================================
import json
import uuid
import datetime
import threading
import hashlib

# ================================
# DJANGO CORE
# ================================
from django.db import models
from django.conf import settings
from django.utils import timezone

# ================================
# DJANGO UTILITIES
# ================================
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.forms.models import model_to_dict
from users.models import User
from django.db import models
from django.conf import settings
from django.utils import timezone
import json
from datetime import timedelta
from django.db import models
from django.utils import timezone
from django.conf import settings

User = settings.AUTH_USER_MODEL


# ================================
# DJANGO SIGNALS
# ================================
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

# ================================
# DJANGO CONTENT TYPES (si utilisé)
# ================================
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

# ================================
# IMPORT LOCAL
# ================================
# Dans vos fichiers de modèles ou de mixins
from django.contrib.contenttypes.models import ContentType
from django.forms.models import model_to_dict
# Importez les fonctions utilitaires depuis l'emplacement exact de votre middleware :
from .middleware import get_current_user, get_current_ip

class AuditMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._etat_initial = self._capturer_etat()

    def _capturer_etat(self):
        if self.pk:
            return model_to_dict(self)
        return {}

    def enregistrer_audit(self, type_action):
        # Utilisation des fonctions de résolutions du thread
        user = get_current_user()
        ip = get_current_ip()
        etat_actuel = self._capturer_etat()

        anciens = {}
        nouveaux = {}

        if type_action == 'MODIFICATION':
            for champ, valeur in etat_actuel.items():
                valeur_anc = self._etat_initial.get(champ)
                if valeur != valeur_anc:
                    anciens[champ] = str(valeur_anc)
                    nouveaux[champ] = str(valeur)

        elif type_action == 'CREATION':
            nouveaux = {k: str(v) for k, v in etat_actuel.items()}

        elif type_action == 'SUPPRESSION':
            anciens = {k: str(v) for k, v in self._etat_initial.items()}

        # Enregistrement dans la table d'audit centralisée
        if nouveaux or anciens or type_action == 'SUPPRESSION':
            from .models import TraceurAudit # Évite les imports circulaires
            TraceurAudit.objects.create(
                content_type=ContentType.objects.get_for_model(self),
                object_id=str(self.pk),
                type_action=type_action,
                table_concernee=self.__class__.__name__,
                etat_ancien=anciens,
                etat_actuel=nouveaux,
                utilisateur=user, # Sera désormais l'instance User JWT réelle et non plus None
                adresse_ip=ip     # Sera l'IP résolue
            )

        if type_action != 'SUPPRESSION':
            self._etat_initial = etat_actuel
# --- Base pour tous tes modèles avec Audit ---
class BaseAuditModel(AuditMixin, models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        action = 'MODIFICATION' if self.pk else 'CREATION'
        super().save(*args, **kwargs)
        self.enregistrer_audit(action)

    def delete(self, *args, **kwargs):
        self.enregistrer_audit('SUPPRESSION')
        super().delete(*args, **kwargs)
        

class ImmutableTraceurAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Les journaux d'audit sont immuables.")

    def delete(self):
        raise ValidationError("Les journaux d'audit sont immuables.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Les journaux d'audit doivent être créés avec leur chaîne de hachage.")


# --- TABLE D'AUDIT GLOBALE ---



class TraceurAudit(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT)
    object_id = models.CharField(max_length=100)  # ✅ FIX UUID
    content_object = GenericForeignKey('content_type', 'object_id')

    type_action = models.CharField(max_length=20)
    table_concernee = models.CharField(max_length=100)

    etat_ancien = models.JSONField(null=True, blank=True)
    etat_actuel = models.JSONField(null=True, blank=True)
    audit_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    module = models.CharField(max_length=100, blank=True)
    entite_cible = models.CharField(max_length=150, blank=True)
    entite_id = models.CharField(max_length=100, blank=True)
    role_utilisateur = models.CharField(max_length=30, blank=True)
    matricule_agent = models.CharField(max_length=50, blank=True)
    etablissement_penitentiaire = models.ForeignKey(
        "Prison", on_delete=models.PROTECT, null=True, blank=True,
        related_name="audit_logs",
    )
    user_agent = models.TextField(blank=True)
    statut_succes_echec = models.BooleanField(default=True)
    previous_hash = models.CharField(max_length=64, blank=True, default="")
    entry_hash = models.CharField(max_length=64, blank=True, default="")

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True
    )

    date_action = models.DateTimeField(default=timezone.now, editable=False)
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)
    objects = models.Manager.from_queryset(ImmutableTraceurAuditQuerySet)()

    def _hash_payload(self):
        return {
            "audit_uuid": str(self.audit_uuid),
            "previous_hash": self.previous_hash,
            "timestamp": self.date_action.isoformat(),
            "user_id": str(self.utilisateur_id or ""),
            "role_utilisateur": self.role_utilisateur,
            "matricule_agent": self.matricule_agent,
            "etablissement_penitentiaire_id": self.etablissement_penitentiaire_id,
            "action": self.type_action,
            "module": self.module,
            "entite_cible": self.entite_cible or self.table_concernee,
            "entite_id": self.entite_id or self.object_id,
            "old_values": self.etat_ancien,
            "new_values": self.etat_actuel,
            "ip_address": str(self.adresse_ip or ""),
            "user_agent": self.user_agent,
            "success": self.statut_succes_echec,
            "content_type_id": self.content_type_id,
            "object_id": self.object_id,
        }

    def _calculate_entry_hash(self):
        serialized = json.dumps(
            self._hash_payload(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            default=str,
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Les journaux d'audit ne peuvent pas être modifiés.")
        if self.audit_uuid is None:
            self.audit_uuid = uuid.uuid4()

        from django.db import transaction

        using = kwargs.get("using") or self._state.db or "default"
        kwargs["using"] = using
        with transaction.atomic(using=using):
            chain_head, _ = AuditChainState.objects.using(using).select_for_update().get_or_create(
                pk=1, defaults={"last_hash": ""}
            )
            self.previous_hash = chain_head.last_hash
            self.entry_hash = self._calculate_entry_hash()
            super().save(*args, **kwargs)
            chain_head.last_hash = self.entry_hash
            chain_head.save(update_fields=["last_hash"], using=using)

    def delete(self, *args, **kwargs):
        raise ValidationError("Les journaux d'audit ne peuvent pas être supprimés.")

    @classmethod
    def verify_hash_chain(cls):
        expected_previous = ""
        for entry in cls.objects.order_by("pk").iterator():
            if entry.audit_uuid is None:
                return False
            if entry.previous_hash != expected_previous:
                return False
            if entry.entry_hash != entry._calculate_entry_hash():
                return False
            expected_previous = entry.entry_hash
        return True

    def __str__(self):
        return f"{self.table_concernee} - {self.type_action}"


class AuditChainState(models.Model):
    last_hash = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        verbose_name = "État de la chaîne d'audit"
        verbose_name_plural = "État de la chaîne d'audit"



class SalleParloir(models.Model):
    nom = models.CharField(max_length=50, unique=True) # Ex: P-01, Salle A
    capacite = models.IntegerField(default=1)
    est_active = models.BooleanField(default=True)

    def __str__(self):
        return self.nom

class ProgrammationVisite(models.Model):
    TYPE_CHOICES = [
        ('FAMILLE', 'Famille'),
        ('AVOCAT', 'Avocat'),
        ('PRO', 'Professionnel'),
    ]

    visiteur_nom = models.CharField(max_length=255)
    # Relation avec ton modèle Detenu existant
    detenu = models.ForeignKey('Detenu', on_delete=models.CASCADE, related_name='visites_programmees')
    salle = models.ForeignKey(SalleParloir, on_delete=models.CASCADE)
    
    date_visite = models.DateField()
    heure_debut = models.TimeField()
    type_visite = models.CharField(max_length=20, choices=TYPE_CHOICES, default='FAMILLE')
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # CONTRAINTE CRITIQUE : Une seule visite par salle/date/heure
        unique_together = ('salle', 'date_visite', 'heure_debut')
        ordering = ['date_visite', 'heure_debut']

    def __str__(self):
        return f"{self.visiteur_nom} -> {self.detenu.nom} ({self.date_visite})"
# ========================
# LOCALISATION & PRISON
# ========================

class Province(AuditMixin, models.Model):
    nom = models.CharField(max_length=100)

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        action = 'MODIFICATION' if self.pk else 'CREATION'
        super().save(*args, **kwargs)
        self.enregistrer_audit(action)

    def delete(self, *args, **kwargs):
        self.enregistrer_audit('SUPPRESSION')
        super().delete(*args, **kwargs)
    
class Ville(AuditMixin, models.Model):
    nom = models.CharField(max_length=100)
    province = models.ForeignKey(Province, on_delete=models.CASCADE)

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        action = 'MODIFICATION' if self.pk else 'CREATION'
        super().save(*args, **kwargs)
        self.enregistrer_audit(action)

    def delete(self, *args, **kwargs):
        self.enregistrer_audit('SUPPRESSION')
        super().delete(*args, **kwargs)

class Prison(AuditMixin, models.Model):
    nom = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    adresse = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    ville = models.ForeignKey(Ville, on_delete=models.CASCADE)
    capacite = models.PositiveBigIntegerField()
    directeur = models.CharField(max_length=100)

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        action = 'MODIFICATION' if self.pk else 'CREATION'
        super().save(*args, **kwargs)
        self.enregistrer_audit(action)

    def delete(self, *args, **kwargs):
        self.enregistrer_audit('SUPPRESSION')
        super().delete(*args, **kwargs)


class AffectationUtilisateur(models.Model):
    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="affectation_penitentiaire",
    )
    etablissement = models.ForeignKey(
        Prison,
        on_delete=models.PROTECT,
        related_name="utilisateurs_habilites",
    )

    class Meta:
        verbose_name = "Affectation d'utilisateur à un établissement"
        verbose_name_plural = "Affectations d'utilisateurs aux établissements"

    def __str__(self):
        return f"{self.utilisateur} — {self.etablissement}"











class Detenu(AuditMixin, models.Model):
    # CHOIX
    SEXE_CHOICES = (('M', 'Masculin'), ('F', 'Féminin'))
    STATUT_MATRIMONIAL = (
        ('CELIBATAIRE', 'Célibataire'), ('MARIE', 'Marié(e)'),
        ('DIVORCE', 'Divorcé(e)'), ('VEUF', 'Veuf/Veuve'), ('UNION_LIBRE', 'Union Libre'),
    )
    STATUT_CH = (
        ('PREVENU', 'Prévenu'), ('DETENU_PREVENTIF', 'Détenu Préventif'),
        ('CONDAMNE', 'Condamné'), ('CONDAMNE_PREVENTIF', 'Condamné Préventif'),
        ('LIBERE', 'Libéré / Expiré'), ('MORT', 'Mort en détention'),
    )

    # CHAMPS DE BASE
    est_supprime = models.BooleanField(default=False)
    date_suppression = models.DateTimeField(null=True, blank=True)
    matricule = models.CharField(max_length=30, unique=True, blank=True)
    nom = models.CharField(max_length=100)
    postnom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    sexe = models.CharField(max_length=1, choices=SEXE_CHOICES)
    date_naissance = models.DateField()
    lieu_naissance = models.CharField(max_length=100, blank=True)
    nationalite = models.CharField(max_length=50, default="Congolaise")
    etat_civil = models.CharField(max_length=20, choices=STATUT_MATRIMONIAL, default='CELIBATAIRE')
    nombre_enfants = models.PositiveIntegerField(default=0)
    profession = models.CharField(max_length=100, blank=True)
    adresse_residence = models.TextField(blank=True)
    nom_pere = models.CharField(max_length=100, null=True, blank=True)
    nom_mere = models.CharField(max_length=100, null=True, blank=True)

    # PHYSIQUE
    taille = models.PositiveIntegerField(null=True, blank=True)
    teint = models.CharField(max_length=50, blank=True, null=True)
    pointure = models.PositiveIntegerField(null=True, blank=True)
    signes_particuliers = models.TextField(blank=True)
    photo = models.ImageField(upload_to="detenus/photos/", blank=True, null=True)

    # --- CHAMPS REQUIS POUR LE SEED ---
    contact_urgence_nom = models.CharField(max_length=150, blank=True, null=True)
    contact_urgence_tel = models.CharField(max_length=20, blank=True, null=True)
    lien_parente = models.CharField(max_length=50, blank=True, null=True)
    autorite_judiciaire = models.CharField(max_length=150, blank=True, null=True)
    regime_alimentaire = models.CharField(max_length=50, default='Normal')

    # LOGISTIQUE & ÉTAT
    prison = models.ForeignKey(Prison, on_delete=models.CASCADE)
    statut_juridique = models.CharField(max_length=30, choices=STATUT_CH, default='PREVENU')
    date_entree = models.DateField(auto_now_add=True)
    solde = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    pavillon_actuel = models.CharField(max_length=50, blank=True, null=True)
    cellule_actuelle = models.CharField(max_length=20, blank=True, null=True)
    etat = models.CharField(max_length=20, default='PRÉSENT')
    est_dangereux = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        action = 'MODIFICATION' if self.pk else 'CREATION'
        
        # Génération matricule intelligente
        if not self.matricule:
            year = datetime.date.today().year
            last = Detenu.objects.filter(matricule__contains=f"MAT-{year}").order_by('-id').first()
            new_num = int(last.matricule.split('-')[-1]) + 1 if last else 1
            self.matricule = f"MAT-{year}-{new_num:04d}"

        super().save(*args, **kwargs)
        self.enregistrer_audit(action)

    def __str__(self):
        return f"{self.matricule} - {self.nom} {self.postnom} {self.prenom}"
    




# --- MODÈLES OPÉRATIONNELS ---

class ActiviteJournaliere(BaseAuditModel):
    TYPE_CHOICES = [
        ('ROUTINE', 'Routine'), 
        ('TRAVAIL', 'Travail'), 
        ('CANTINE', 'Cantine'), 
        ('LOISIR', 'Loisir')
    ]
    
    label = models.CharField(max_length=200)
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='activites_journalieres',
    )
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    type_activite = models.CharField(max_length=20, choices=TYPE_CHOICES)
    nb_detenus_prevus = models.IntegerField()
    est_actuelle = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.label} ({self.type_activite})"

class RationAlimentaire(BaseAuditModel):
    REPAS_CHOICES = [
        ('PETIT_DEJ', 'Petit Déjeuner'), 
        ('DEJEUNER', 'Déjeuner'), 
        ('DINER', 'Dîner')
    ]
    
    date = models.DateField(auto_now_add=True)
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='rations_alimentaires',
    )
    repas = models.CharField(max_length=20, choices=REPAS_CHOICES)
    total_servi = models.IntegerField(default=0)
    total_attendu = models.IntegerField()
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.repas} - {self.date}"

class Corvee(BaseAuditModel):
    STATUT_CHOICES = [
        ('EN_COURS', 'En cours'), 
        ('TERMINE', 'Terminé'), 
        ('INCIDENT', 'Incident')
    ]
    
    label = models.CharField(max_length=200)
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='corvees',
    )
    responsable_equipe = models.CharField(max_length=100)
    detenus_assignes = models.ManyToManyField('Detenu', related_name="corvees")
    statut = models.CharField(max_length=50, choices=STATUT_CHOICES, default="EN_COURS")
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.label} - {self.statut}"
    







    



# On suppose que ton modèle de base d'audit est importé correctement
# from core.models import BaseAuditModel

class DossierJudiciaire(BaseAuditModel):
    """
    Pivot central du suivi pénal d'un détenu avec algorithme
    intégré de calcul de fin de peine (Quantum) et suivi des alertes.
    """
    # Relation unique : Un détenu = Un dossier actif
    detenu = models.OneToOneField(
        'Detenu', 
        on_delete=models.CASCADE, 
        related_name="dossier_judiciaire"
    )
    
    # --- RÉFÉRENCES OFFICIELLES ---
    numero_rmp = models.CharField(
        max_length=50, 
        verbose_name="N° R.M.P", 
        null=True,
        help_text="Registre du Ministère Public (ex: 1234/PG/026)"
    )
    numero_rp = models.CharField(
        max_length=50, 
        blank=True, 
        null=True, 
        verbose_name="N° R.P", 
        help_text="Registre Public du Tribunal"
    )

    # --- ACTEURS JUDICIAIRES ---
    parquet_origine = models.ForeignKey(
        'Parquet', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    tribunal_saisi = models.CharField(
        max_length=150, 
        null=True,
        verbose_name="Tribunal / Juridiction"
    )
    magistrat_instructeur = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        verbose_name="Magistrat en charge"
    )

    # --- INFRACTIONS ET PEINE ---
    chef_inculpation = models.TextField(
        verbose_name="Préventions / Infractions",
        help_text="Ex: Vol à main armée, Association de malfaiteurs",
        null=True, 
        blank=True
    )
    peine_prononcee = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        verbose_name="Peine (si condamné)",
        help_text="Ex: 5 ans de servitude pénale principale"
    )
    
    # --- DATES CLÉS ---
    date_faits = models.DateField(null=True, blank=True)
    date_jugement = models.DateField(null=True, blank=True)

    # --- INPUTS POUR L'ALGORITHME DE CALCUL ---
    date_debut_detention = models.DateField(
        null=True,
        blank=True,
        help_text="Date effective de l'arrestation (incluant la garde à vue / mandat de dépôt)"
    )
    peine_ans = models.PositiveIntegerField(default=0, verbose_name="Peine (Années)")
    peine_mois = models.PositiveIntegerField(default=0, verbose_name="Peine (Mois)")
    peine_jours = models.PositiveIntegerField(default=0, verbose_name="Peine (Jours)")

    # --- OUTPUTS DE L'ALGO & ALERTES ---
    date_expiration_peine = models.DateField(
        null=True, 
        blank=True, 
        verbose_name="Date de libération prévue/calculée"
    )
    alerte_sortie_declenchee = models.BooleanField(
        default=False,
        help_text="Devient True quand l'alerte des 15 jours a été envoyée"
    )

    def __str__(self):
        return f"Dossier {self.numero_rmp} - {self.detenu.nom}"

    # 🧠 ALGORITHME / LOGIQUE MÉTIER DE CALCUL
    def calculer_date_sortie(self):
        """
        Calcule mathématiquement la date d'expiration de la peine (Quantum)
        à partir de la date de début de détention.
        """
        if not self.date_debut_detention:
            return None

        start_date = self.date_debut_detention

        # 1. Ajout des années (gère les années bissextiles proprement via remplacement)
        try:
            target_date = start_date.replace(year=start_date.year + self.peine_ans)
        except ValueError:
            # Gère le cas rare du 29 février si l'année cible n'est pas bissextile
            target_date = start_date.replace(year=start_date.year + self.peine_ans, day=28)

        # 2. Ajout des mois (Logique de débordement des mois de l'année)
        total_months = target_date.month + self.peine_mois
        year_overflow = (total_months - 1) // 12
        new_month = (total_months - 1) % 12 + 1
        new_year = target_date.year + year_overflow

        # Gestion sécurisée des fins de mois compliquées (ex: 31 Janvier + 1 mois -> 28 Février)
        fallback_day = target_date.day
        while True:
            try:
                target_date = target_date.replace(year=new_year, month=new_month, day=fallback_day)
                break
            except ValueError:
                fallback_day -= 1 # Réduit le jour (31 -> 30 -> 29 -> 28) jusqu'à ce que ça passe

        # 3. Ajout des jours restants
        target_date += timedelta(days=self.peine_jours)

        self.date_expiration_peine = target_date
        return target_date

    def save(self, *args, **kwargs):
        # L'algorithme recalcule automatiquement la date avant chaque sauvegarde en base
        if self.date_debut_detention:
            self.calculer_date_sortie()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Dossier Judiciaire"
        verbose_name_plural = "Dossiers Judiciaires"




# =================================================================
# 2. DOCUMENTS D'ÉCROU (Audit + Soft Delete)
# =================================================================
class DocumentEcrou(BaseAuditModel):
    TYPE_DOC = (
        ('MAP', 'Mandat d\'Arrêt Provisoire'),
        ('ODP', 'Ordonnance de Détention Préventive'),
        ('JUGEMENT', 'Jugement de Condamnation'),
        ('ARRET', 'Arrêt de Justice/Appel'),
        ('LRP', 'Levée de l\'Écrou'), 
    )
    
    detenu = models.ForeignKey(
        'Detenu', 
        on_delete=models.CASCADE, 
        related_name='documents'
    )
    
    type_document = models.CharField(max_length=20, choices=TYPE_DOC)
    numero_document = models.CharField(
        max_length=100, 
        verbose_name="Référence du document",
        help_text="N° de Dossier RMP, RP ou extrait de jugement"
    )
    
    parquet_emetteur = models.ForeignKey(
        'Parquet', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )

    fichier_scanne = models.FileField(
        upload_to="ecrous/documents/%Y/%m/", 
        help_text="Fichier PDF ou Image du document officiel"
    )
    
    date_emission = models.DateField(verbose_name="Date de signature")
    date_expiration = models.DateField(
        null=True, 
        blank=True, 
        verbose_name="Date d'expiration légale"
    )
    VERIFICATION_CHOICES = (
        ("A_VERIFIER", "À vérifier"),
        ("VALIDE", "Vérifié par un agent habilité"),
        ("REJETE", "À régulariser"),
    )
    verification_statut = models.CharField(
        max_length=20,
        choices=VERIFICATION_CHOICES,
        default="A_VERIFIER",
    )
    enregistre_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents_ecrou_enregistres",
    )
    verifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents_ecrou_verifies",
    )
    date_verification = models.DateTimeField(null=True, blank=True)
    note_verification = models.TextField(blank=True)

    # Gestion de la corbeille
    est_archive = models.BooleanField(default=False)
    date_archivage = models.DateTimeField(null=True, blank=True)

    def delete(self, *args, **kwargs):
        """
        Surcharge : Au lieu de supprimer de la BDD, on archive et on log l'action.
        """
        self.est_archive = True
        self.date_archivage = timezone.now()
        # On appelle le save() du parent pour déclencher l'audit 'MODIFICATION'
        self.save()

    def restore(self):
        """Sortir un document de la corbeille"""
        self.est_archive = False
        self.date_archivage = None
        self.save()

    def __str__(self):
        return f"{self.get_type_document_display()} - {self.detenu.nom} ({self.numero_document})"

    class Meta:
        verbose_name = "Document d'Écrou"
        verbose_name_plural = "Documents d'Écrous"


# =================================================================
# 3. HISTORIQUE SPÉCIFIQUE (Log technique dédié)
# =================================================================
class DocumentEcrouHistory(models.Model):
    """
    Table de log rapide pour l'affichage frontal des modifications de documents.
    """
    document = models.ForeignKey(DocumentEcrou, on_delete=models.CASCADE, related_name='historique')
    utilisateur = models.CharField(max_length=100)
    action = models.CharField(max_length=50) 
    champ = models.CharField(max_length=100) 
    ancienne_valeur = models.TextField(null=True)
    nouvelle_valeur = models.TextField(null=True)
    date_action = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_action']


class ProlongationDetention(BaseAuditModel):
    VERIFICATION_CHOICES = (
        ("A_VERIFIER", "À vérifier"),
        ("VALIDEE", "Validée par un agent habilité"),
        ("REJETEE", "À régulariser"),
    )

    document_initial = models.ForeignKey(
        DocumentEcrou,
        on_delete=models.PROTECT,
        related_name="prolongations_emises",
    )
    document_prolongation = models.OneToOneField(
        DocumentEcrou,
        on_delete=models.PROTECT,
        related_name="prolongation_de",
    )
    date_expiration_precedente = models.DateField()
    statut_verification = models.CharField(
        max_length=20,
        choices=VERIFICATION_CHOICES,
        default="A_VERIFIER",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="prolongations_detention_creees",
    )
    verifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prolongations_detention_verifiees",
    )
    date_verification = models.DateTimeField(null=True, blank=True)
    note_verification = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_creation"]

    def clean(self):
        super().clean()
        errors = {}
        source = self.document_initial
        extension = self.document_prolongation

        if source.pk and extension.pk and source.pk == extension.pk:
            errors["document_prolongation"] = "La pièce de prolongation doit être distincte du titre initial."
        if source.type_document != "ODP" or extension.type_document != "ODP":
            errors["document_prolongation"] = "Une prolongation doit être liée à des documents ODP."
        if source.detenu_id != extension.detenu_id:
            errors["document_prolongation"] = "Les deux pièces doivent concerner le même détenu."
        if source.est_archive or extension.est_archive:
            errors["document_prolongation"] = "Une pièce archivée ne peut pas appuyer une prolongation."
        if source.verification_statut != "VALIDE":
            errors["document_initial"] = "Le titre initial doit être vérifié avant d'être prolongé."
        if not extension.fichier_scanne:
            errors["document_prolongation"] = "La pièce officielle de prolongation doit être jointe."
        if not source.date_expiration or not extension.date_expiration:
            errors["document_prolongation"] = "Les dates d'expiration doivent figurer sur les pièces."
        elif extension.date_expiration <= source.date_expiration:
            errors["document_prolongation"] = "La nouvelle échéance doit être postérieure à la précédente."
        if extension.date_emission < source.date_emission:
            errors["document_prolongation"] = "La date d'émission de la prolongation précède le titre initial."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"Prolongation {self.document_prolongation.numero_document} "
            f"du détenu {self.document_initial.detenu.matricule}"
        )


class TacheVigie(BaseAuditModel):
    TYPE_CHOICES = (
        ("VERIFIER_TITRE", "Vérifier une pièce juridique"),
        ("SUIVRE_ECHEANCE", "Suivre une échéance"),
        ("REGULARISER_TITRE", "Régulariser une pièce rejetée"),
        ("SUIVRE_PROLONGATION", "Vérifier une prolongation"),
        ("AUTRE", "Autre suivi procédural"),
    )
    NIVEAU_CHOICES = (
        ("INFORMATION", "Information"),
        ("ATTENTION", "À surveiller"),
        ("URGENT", "Urgent"),
        ("CRITIQUE", "Critique"),
    )
    STATUT_CHOICES = (
        ("OUVERTE", "Ouverte"),
        ("EN_COURS", "En cours"),
        ("TERMINEE", "Terminée"),
        ("ANNULEE", "Annulée"),
    )

    detenu = models.ForeignKey(
        Detenu,
        on_delete=models.PROTECT,
        related_name="taches_vigie",
    )
    document = models.ForeignKey(
        DocumentEcrou,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="taches_vigie",
    )
    prolongation = models.ForeignKey(
        ProlongationDetention,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="taches_vigie",
    )
    type_tache = models.CharField(max_length=30, choices=TYPE_CHOICES)
    titre = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    niveau = models.CharField(
        max_length=20,
        choices=NIVEAU_CHOICES,
        default="ATTENTION",
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default="OUVERTE",
    )
    date_echeance = models.DateField(null=True, blank=True)
    cle_automatique = models.CharField(
        max_length=160,
        null=True,
        blank=True,
        unique=True,
    )
    assigne_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="taches_vigie_assignees",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="taches_vigie_creees",
    )
    termine_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="taches_vigie_terminees",
    )
    resolution = models.TextField(blank=True)
    date_terminee = models.DateTimeField(null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date_echeance", "-date_creation"]

    def __str__(self):
        return f"{self.get_niveau_display()} — {self.titre}"


# =================================================================
# 4. LIBÉRATION (Audit + Workflow)
# =================================================================
class Liberation(BaseAuditModel):
    """
    Processus de sortie définitive du détenu.
    """
    detenu = models.OneToOneField(
        'Detenu', 
        on_delete=models.CASCADE, 
        related_name='dossier_liberation'
    )
    motif = models.CharField(max_length=100)
    date_liberation = models.DateField()
    autorite_ordonnante = models.CharField(max_length=255, blank=True, null=True)
    observations = models.TextField(blank=True, null=True)
    
    # Fichier OML (Ordre de Mise en Liberté)
    fichier_oml = models.FileField(upload_to='liberations/oml/', blank=True, null=True)
    
    # Validation du workflow administratif
    workflow_juridictionnelle = models.BooleanField(default=False)
    workflow_parquet = models.BooleanField(default=False)
    workflow_greffe = models.BooleanField(default=False)
    workflow_restitution = models.BooleanField(default=False) # Remise des effets personnels
    
    date_enregistrement = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Libération de {self.detenu.nom} - {self.date_liberation}"
# ========================
# HISTORIQUE LIBERATION
# ========================

# ========================
# CELLULE & AFFECTATION
# ========================


# --- MODÈLES ---

class Pavillon(BaseAuditModel):
    TYPES_ZONE = (
        ('NORMAL', 'Zone Standard'),
        ('ISOLEMENT', 'Isolement / Sanction'),
        ('HAUTE_SECURITE', 'Haute Sécurité (Dangerosité Élevée)'),
        ('INFIRMERIE', 'Zone Médicale'),
        ('FEMME', 'Quartier Femmes'),
    )
    nom = models.CharField(max_length=100)
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='pavillons',
    )
    type_zone = models.CharField(max_length=20, choices=TYPES_ZONE, default='NORMAL')
    description = models.TextField(blank=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('prison', 'nom'),
                name='unique_pavillon_name_per_prison',
            ),
        ]

    def __str__(self):
        return f"{self.nom} [{self.get_type_zone_display()}]"

class PavillonHistory(models.Model):
    pavillon = models.ForeignKey(Pavillon, on_delete=models.CASCADE, related_name='history')
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    date_modification = models.DateTimeField(auto_now_add=True)
    etat_ancien = models.JSONField()
    etat_actuel = models.JSONField()
    action = models.CharField(max_length=50) # ex: 'UPDATE', 'RESTORE'

    class Meta:
        ordering = ['-date_modification']

from django.db import models
from django.conf import settings

class Cellule(BaseAuditModel):
    pavillon = models.ForeignKey('Pavillon', on_delete=models.CASCADE, related_name="cellules")
    numero = models.CharField(max_length=20)
    capacite_max = models.PositiveIntegerField()
    is_deleted = models.BooleanField(default=False) # Pour la corbeille

    @property
    def occupation_actuelle(self):
        # On compte les affectations actives (sans date de sortie)
        return self.affectations.filter(date_sortie__isnull=True).count()

    @property
    def est_pleine(self):
        return self.occupation_actuelle >= self.capacite_max

    def __str__(self):
        return f"Cellule {self.numero} (Pav. {self.pavillon.nom})"

class CelluleHistory(models.Model):
    cellule = models.ForeignKey(Cellule, on_delete=models.CASCADE, related_name='history')
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    date_modification = models.DateTimeField(auto_now_add=True)
    etat_ancien = models.JSONField()
    etat_actuel = models.JSONField()
    action = models.CharField(max_length=50) # ex: 'UPDATE', 'RESTORE'



# ================================
# AFFECTATION
# ================================
class AffectationCellule(models.Model):
    detenu = models.ForeignKey('core.Detenu', on_delete=models.CASCADE, related_name="affectations")
    cellule = models.ForeignKey('core.Cellule', on_delete=models.CASCADE, related_name="affectations")

    date_entree = models.DateTimeField(default=timezone.now)
    date_sortie = models.DateTimeField(null=True, blank=True)

    motif_affectation = models.CharField(max_length=200, blank=True, null=True)
    is_deleted = models.BooleanField(default=False)

    def clean(self):
        if self.date_sortie is None and not self.is_deleted:

            if self.pk is None and self.cellule.est_pleine:
                raise ValidationError(f"La cellule {self.cellule.numero} est saturée.")

            if self.detenu.est_dangereux and self.cellule.pavillon.type_zone not in ['HAUTE_SECURITE', 'ISOLEMENT']:
                raise ValidationError("SÉCURITÉ : Détenu dangereux interdit en zone standard !")

            if (not self.detenu.est_dangereux) and self.cellule.pavillon.type_zone == 'HAUTE_SECURITE':
                raise ValidationError("ERREUR : détenu standard interdit en haute sécurité")

    def save(self, *args, **kwargs):
        if not self.date_entree:
            self.date_entree = timezone.now()

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.detenu.nom} {self.detenu.prenom} -> {self.cellule.numero}"


# ================================
# HISTORIQUE
# ================================
class AffectationCelluleHistory(models.Model):
    affectation = models.ForeignKey(AffectationCellule, on_delete=models.CASCADE, related_name='logs')
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    date_modification = models.DateTimeField(auto_now_add=True)

    detenu_nom = models.CharField(max_length=255, null=True, blank=True)
    cellule_numero = models.CharField(max_length=50, null=True, blank=True)
    pavillon_nom = models.CharField(max_length=100, null=True, blank=True)

    etat_ancien = models.JSONField(null=True)
    etat_actuel = models.JSONField()

    action = models.CharField(max_length=50)

    class Meta:
        verbose_name_plural = "Histories - Affectations"
        ordering = ['-date_modification']


# ================================
# PRE SAVE (ANCIEN ETAT)
# ================================
@receiver(pre_save, sender=AffectationCellule)
def capture_ancien_etat(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_obj = AffectationCellule.objects.get(pk=instance.pk)
            instance._old_state = model_to_dict(old_obj)
        except AffectationCellule.DoesNotExist:
            instance._old_state = None
    else:
        instance._old_state = None


# ================================
# POST SAVE (SAFE + FIX COMPLET)
# ================================
@receiver(post_save, sender=AffectationCellule)
def create_history_and_sync_detenu(sender, instance, created, **kwargs):
    # 🔥 ANTI BOUCLE SIGNAL
    if getattr(instance, "_skip_signal", False):
        return

    try:
        # ================================
        # ACTION
        # ================================
        action = 'CREATE' if created else 'UPDATE'

        if instance.is_deleted and instance._old_state and not instance._old_state.get('is_deleted'):
            action = 'DELETE'
        elif not instance.is_deleted and instance._old_state and instance._old_state.get('is_deleted'):
            action = 'RESTORE'

        # ================================
        # ETAT ACTUEL
        # ================================
        etat_actuel_dict = model_to_dict(instance)
        detenu_nom_complet = f"{instance.detenu.nom} {instance.detenu.prenom or ''}".strip()
        etat_actuel_dict['detenu_nom'] = detenu_nom_complet
        etat_actuel_dict['cellule_numero'] = instance.cellule.numero
        etat_actuel_dict['pavillon_nom'] = getattr(instance.cellule.pavillon, 'nom', str(instance.cellule.pavillon))

        etat_actuel_clean = json.loads(json.dumps(etat_actuel_dict, cls=DjangoJSONEncoder))

        # ================================
        # ETAT ANCIEN
        # ================================
        etat_ancien_clean = None
        if instance._old_state:
            old_dict = instance._old_state
            old_dict['detenu_nom'] = detenu_nom_complet
            etat_ancien_clean = json.loads(json.dumps(old_dict, cls=DjangoJSONEncoder))

        # ================================
        # HISTORIQUE
        # ================================
        AffectationCelluleHistory.objects.create(
            affectation=instance,
            detenu_nom=detenu_nom_complet,
            cellule_numero=instance.cellule.numero,
            pavillon_nom=getattr(instance.cellule.pavillon, 'nom', str(instance.cellule.pavillon)),
            etat_ancien=etat_ancien_clean,
            etat_actuel=etat_actuel_clean,
            action=action
        )

        # ================================
        # SYNC DETENU (FIX IMPORTANT)
        # ================================
        if not instance.is_deleted and instance.date_sortie is None:
            from core.models import Detenu
            
            # 🔥 LE FIX EST ICI : On force la conversion en chaîne de caractères avec str()
            # pour éviter le TypeError avec le CharField
            nom_pavillon = str(getattr(instance.cellule.pavillon, 'nom', instance.cellule.pavillon))
            numero_cellule = str(instance.cellule.numero)

            Detenu.objects.filter(id=instance.detenu.id).update(
                pavillon_actuel=nom_pavillon,  
                cellule_actuelle=numero_cellule
            )

    except Exception as e:
        # 🔥 EMPÊCHE LE 500 ERROR DE REMONTER AU FRONT
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"SIGNAL ERROR (ignored): {str(e)}")

# --- MODÈLE D'HISTORIQUE PERSONNALISÉ TRIBUNAL ---


class Tribunal(BaseAuditModel):
    TYPES = [
        ('TRIPAIX', 'Tribunal de Paix'),
        ('TGI', 'Tribunal de Grande Instance'),
        ('COMMERCIAL', 'Tribunal de Commerce'),
        ('TRAVAIL', 'Tribunal du Travail'),
        ('MILITAIRE', 'Juridiction Militaire'),
        ('COUR_APPEL', "Cour d'Appel"),
        ('COUR_CASSATION', 'Cour de Cassation'),
    ]

    nom = models.CharField(max_length=255, unique=True)
    type_juridiction = models.CharField(max_length=50, choices=TYPES)
    ville = models.CharField(max_length=100)
    commune = models.CharField(max_length=100, blank=True)
    adresse = models.TextField(blank=True)

    def __str__(self):
        return self.nom





# --- FIN MODÈLE D'HISTORIQUE PERSONNALISÉ TRIBUNAL ---




# --- MODÈLE D'HISTORIQUE PERSONNALISÉ P ---

class Parquet(BaseAuditModel):
    TYPE_PARQUET = (
        ('PG', 'Parquet Général'),
        ('PGI', 'Parquet de Grande Instance'),
        ('PP', 'Parquet près Tribunal de Paix'),
        ('PM', 'Parquet Militaire'),
    )

    nom = models.CharField(max_length=200)
    tribunal = models.ForeignKey(
        Tribunal,
        on_delete=models.CASCADE,null=True, blank=True,
        related_name="parquets"
    )
    ville = models.CharField(max_length=100, default="Kinshasa")
    type_parquet = models.CharField(max_length=10, choices=TYPE_PARQUET)
    adresse = models.TextField(blank=True)
    contact_procureur = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.nom} → {self.tribunal.nom}"










class MouvementExterieur(BaseAuditModel):
    DESTINATIONS = [
        ('TRIBUNAL', 'Tribunal / Parquet'), 
        ('HÔPITAL', 'Hôpital / Centre de Santé'), 
        ('TRANSFERT', 'Transfèrement Pénitentiaire'),
        ('AUTRE', 'Autre (Humanitaire/Exceptionnel)')
    ]
    
    TYPES_ACTE = [
        ('MANDAT_EXTRACTION', "Mandat d'Extraction"),
        ('MANDAT_AMENER', "Mandat d'Amener"),
        ('REQUISITION_PARQUET', "Réquisition du Parquet"),
        ('ORDONNANCE_COMPARUTION', "Ordonnance de Comparution"),
        ('ORDRE_SOINS', "Ordre d'Extraction pour Soins"),
        ('ORDRE_TRANSFERT', "Ordre de Transfèrement"),
        ('AUTRE_ACTE', "Autre Document Officiel"),
    ]

    STATUTS = [
        ('HORS MURS', 'Hors Murs'), 
        ('RETOURNE', 'Retourné')
    ]

    detenu = models.ForeignKey('Detenu', on_delete=models.CASCADE, related_name="mouvements")
    tribunal = models.ForeignKey(
        'Tribunal', on_delete=models.SET_NULL, null=True, blank=True,
        help_text="Spécifier la juridiction si destination = TRIBUNAL"
    )

    type_acte = models.CharField(max_length=30, choices=TYPES_ACTE, default='MANDAT_EXTRACTION')
    num_reference_acte = models.CharField(max_length=100, null=True, blank=True)
    
    destination = models.CharField(max_length=100, choices=DESTINATIONS)
    motif_details = models.TextField(blank=True)
    escorte = models.CharField(max_length=100)
    
    mandat_verifie = models.BooleanField(default=False)
    ordre_mission_verifie = models.BooleanField(default=False)

    heure_sortie = models.DateTimeField(auto_now_add=True)
    heure_retour = models.DateTimeField(null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUTS, default='HORS MURS')
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save()


    class Meta:
        verbose_name = "Mouvement Extérieur"
        verbose_name_plural = "Mouvements Extérieurs"
        ordering = ['-heure_sortie']

    def __str__(self):
        return f"{self.detenu.nom} - {self.get_type_acte_display()} ({self.num_reference_acte})"

    def marquer_retour(self):
        self.heure_retour = timezone.now()
        self.statut = 'RETOURNE'
        self.save()




# Modèle pour l'Historique (Audit Trail)
class HistoriqueMouvement(BaseAuditModel):
    ACTION_CHOICES = [
        ('CREATE', 'Création'),
        ('UPDATE', 'Modification'),
        ('DELETE', 'Suppression (Archive)'),
        ('RESTORE', 'Restauration'),
    ]

    mouvement = models.ForeignKey(MouvementExterieur, on_delete=models.CASCADE, related_name='logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    date_modification = models.DateTimeField(auto_now_add=True)
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    
    # Stockage JSON des états
    etat_ancien = models.JSONField(null=True)
    etat_actuel = models.JSONField(null=True)

    class Meta:
        ordering = ['-date_modification']









# =================================================================
# 1. SÉCURITÉ & BIOMÉTRIE
# =================================================================

class BiometrieDetenu(BaseAuditModel):
    detenu = models.OneToOneField(Detenu, on_delete=models.CASCADE, related_name="biometrie")
    empreintes_digitale = models.JSONField(help_text="Templates des 10 doigts")
    face_encoding = models.TextField(help_text="Signature faciale", null=True, blank=True)
    date_enrolement = models.DateTimeField(auto_now_add=True)

class Watchlist(BaseAuditModel):
    nom_complet = models.CharField(max_length=255)
    motif = models.TextField()
    numero_piece_identite = models.CharField(max_length=100, unique=True, null=True)
    photo_reference = models.ImageField(upload_to='watchlist_photos/', null=True)
    niveau_danger = models.CharField(max_length=50, choices=[('ROUGE', 'Interdiction Totale'), ('ORANGE', 'Fouille Intégrale')])
    date_ajout = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ALERTE: {self.nom_complet}"

# =================================================================
# 2. GESTION DES VISITES
# =================================================================

class Visiteur(BaseAuditModel):
    TYPE_CHOICES = [
        ('AVOCAT', 'Avocat (Confidentiel)'),
        ('FAMILLE', 'Famille'),
        ('AMI', 'Ami'),
        ('PROFESSIONNEL', 'Professionnel/ONG'),
        ('CONJUGALE', 'Visite Conjugale'),
        ('OFFICIEL', 'Autorité/Renseignement'),
    ]

    STATUT_CHOICES = [
        ('EN ATTENTE', 'En Attente'),
        ('EN PARLOIR', 'En Parloir'),
        ('TERMINE', 'Terminé'),
        ('REFUSE', 'Accès Refusé'),
    ]

    uuid_national = models.UUIDField(default=uuid.uuid4, editable=False)
    token = models.CharField(max_length=50, unique=True, null=True, blank=True)
    nom_complet = models.CharField(max_length=255, null=True, blank=True)
    telephone = models.CharField(max_length=20, null=True, blank=True)
    piece_identite_numero = models.CharField(max_length=50, null=True, blank=True)
    piece_identite_url = models.ImageField(upload_to='identites/', null=True, blank=True)
    effets_consignes = models.TextField(null=True, blank=True, verbose_name="Objets déposés à l'entrée")
    detenu_visite = models.ForeignKey(Detenu, on_delete=models.CASCADE, null=True, related_name='visites')
    type_visiteur = models.CharField(max_length=20, choices=TYPE_CHOICES, default="FAMILLE")
    relation_detenu = models.CharField(max_length=100, null=True, blank=True)
    
    # Sécurité
    alerte_securite = models.BooleanField(default=False)
    notes_renseignement = models.TextField(blank=True, null=True)
    photo_capturee = models.TextField(blank=True, null=True) 
    est_confidentiel = models.BooleanField(default=False)
    niveau_alerte = models.IntegerField(default=0)
    observations_securite = models.TextField(null=True, blank=True)
    objets_consignes = models.TextField(null=True, blank=True)

    heure_entree = models.DateTimeField(default=timezone.now)
    heure_sortie = models.DateTimeField(null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='EN ATTENTE')

    class Meta:
        ordering = ['-heure_entree']
        indexes = [
            models.Index(fields=['nom_complet', 'type_visiteur']),
            models.Index(fields=['statut']),
            models.Index(fields=['token']),
        ]

    def save(self, *args, **kwargs):
        if self.type_visiteur == 'AVOCAT':
            self.est_confidentiel = True
        super().save(*args, **kwargs)

class RegistreVisite(BaseAuditModel):
    visiteur = models.ForeignKey(Visiteur, on_delete=models.CASCADE)
    detenu = models.ForeignKey(Detenu, on_delete=models.CASCADE)
    type_visite = models.CharField(max_length=50, choices=[('FAMILLE', 'Famille'), ('CONJUGALE', 'Conjugale'), ('AVOCAT', 'Avocat')])
    heure_entree = models.DateTimeField(auto_now_add=True)
    heure_sortie = models.DateTimeField(null=True, blank=True)

# =================================================================
# 3. MÉDICAL
# =================================================================

class DossierMedical(BaseAuditModel):
    detenu = models.ForeignKey(Detenu, on_delete=models.CASCADE)
    date_consultation = models.DateTimeField(auto_now_add=True)
    diagnostic = models.TextField()
    ordonnance = models.TextField()
    medecin_responsable = models.CharField(max_length=100)

class Consultation(BaseAuditModel):
    PRIORITES = [('URGENT', '🔴 Urgent'), ('HAUTE', '🟡 Haute'), ('NORMALE', '🟢 Normale')]
    STATUTS = [('EN ATTENTE', '⏳ En Attente'), ('EN EXAMEN', '🩺 En Examen'), ('TRAITÉ', '✅ Traité')]
    
    detenu = models.ForeignKey(Detenu, on_delete=models.CASCADE, related_name='consultations')
    motif = models.CharField(max_length=255)
    priorite = models.CharField(max_length=20, choices=PRIORITES, default='NORMALE')
    statut = models.CharField(max_length=20, choices=STATUTS, default='EN ATTENTE')
    observations = models.TextField(blank=True, verbose_name="Observations cliniques")
    prescription = models.TextField(blank=True, null=True, help_text="Médicaments et posologie")
    date_creation = models.DateTimeField(auto_now_add=True)
    date_maj = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Consultation Médicale"
        ordering = ['-date_creation']

# =================================================================
# 4. LOG D'AUDIT (Le système central)
# =================================================================

class JournalAudit(models.Model):
    """
    Cette table centralise tous les logs d'actions.
    Tous les modèles au-dessus écrivent ici via le signal ou le mixin.
    """
    utilisateur = models.CharField(max_length=100) # Ou FK vers User
    action = models.CharField(max_length=255)
    date_action = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True)

    class Meta:
        ordering = ['-date_action']

import uuid
from django.db import models, transaction
from django.conf import settings
from django.utils import timezone
# Assure-toi d'importer ton BaseAuditModel et Detenu ici


# =================================================================
# 1. MÉDICAL & CANTINE
# =================================================================

class StockMedicament(BaseAuditModel):
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stocks_medicaments',
    )
    nom = models.CharField(max_length=100)
    quantite = models.IntegerField()
    bloc_concerne = models.CharField(max_length=50) 
    heure_distribution = models.TimeField()

    def __str__(self):
        return f"{self.nom} - {self.quantite} (Bloc: {self.bloc_concerne})"

class ArticleCantine(BaseAuditModel):
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='articles_cantine',
    )
    nom = models.CharField(max_length=100)
    prix = models.DecimalField(max_digits=10, decimal_places=2) 
    stock = models.IntegerField(default=0)
    disponible = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nom} ({self.prix} $)"

class TransactionCantine(BaseAuditModel):
    detenu = models.ForeignKey(Detenu, on_delete=models.CASCADE, related_name='achats_cantine')
    date = models.DateTimeField(default=timezone.now)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    details = models.TextField(help_text="Liste des articles achetés (format JSON ou texte)")
    
    def save(self, *args, **kwargs):
        """Déduit automatiquement le montant du solde du détenu."""
        with transaction.atomic():
            if not self.pk: # Seulement à la création
                self.detenu.solde -= self.total
                self.detenu.save()
            super().save(*args, **kwargs)

    def __str__(self):
        return f"Achat {self.detenu.nom} - {self.total}$ - {self.date.strftime('%d/%m/%Y')}"

# =================================================================
# 2. ACTIVITÉS & JOURNALISATION
# =================================================================

class JournalActivite(models.Model):
    ACTIONS = (
        ('CREATION', 'Ouverture Dossier'),
        ('EDITION', 'Modification'),
        ('MOUVEMENT', 'Mouvement Interne'),
        ('CORBEILLE', 'Mise en Corbeille'),
        ('RESTAURATION', 'Restauration'),
    )

    detenu = models.ForeignKey(Detenu, on_delete=models.CASCADE, related_name='historique')
    action = models.CharField(max_length=20, choices=ACTIONS)
    description = models.TextField()
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True,
        blank=True
    )
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)
    date_action = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_action']

# =================================================================
# 3. RESSOURCES HUMAINES (Agents & Pointage)
# =================================================================

class Agent(BaseAuditModel):
    STATUT_CHOICES = [
        ('EN POSTE', 'En Poste'),
        ('CONGÉ', 'En Congé'),
        ('MISSION', 'En Mission'),
        ('ALERTE', 'Alerte Pointage'),
    ]

    SECTEUR_CHOICES = [
        ('SECURITE', 'Sécurité Intérieure'),
        ('LOGISTIQUE', 'Logistique'),
        ('ADMIN', 'Administration / Greffe'),
        ('MEDICAL', 'Unité Médicale'),
    ]

    # --- IDENTIFICATION ---
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='agents',
    )
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    matricule = models.CharField(max_length=50, unique=True, db_index=True)
    nni = models.CharField(max_length=20, unique=True, verbose_name="Numéro National d'Identité")
    
    # --- ÉTAT CIVIL ---
    nom = models.CharField(max_length=100)
    postnom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    sexe = models.CharField(max_length=1, choices=[('M', 'Masculin'), ('F', 'Féminin')])
    date_naissance = models.DateField()
    lieu_naissance = models.CharField(max_length=255)
    groupe_sanguin = models.CharField(max_length=5, choices=[
        ('A+', 'A+'), ('A-', 'A-'), ('B+', 'B+'), ('B-', 'B-'), 
        ('AB+', 'AB+'), ('AB-', 'AB-'), ('O+', 'O+'), ('O-', 'O-')
    ], null=True)

    # --- CARRIÈRE ---
    grade = models.CharField(max_length=100)
    echelon = models.CharField(max_length=50, blank=True)
    date_prise_fonction = models.DateField(null=True)
    date_fin_contrat = models.DateField(null=True, blank=True)
    est_officier_judiciaire = models.BooleanField(default=False)
    date_enrolement = models.DateTimeField(auto_now_add=True)
    
    # --- CONTACT ---
    telephone = models.CharField(max_length=20)
    email_professionnel = models.EmailField(unique=True)
    adresse_residence = models.TextField()
    contact_urgence_nom = models.CharField(max_length=255)
    contact_urgence_tel = models.CharField(max_length=20)

    # --- BIOMÉTRIE & SÉCURITÉ ---
    photo = models.ImageField(upload_to='agents/photos/', null=True, blank=True)
    scan_signature = models.ImageField(upload_to='agents/signatures/', null=True, blank=True)
    empreinte_digitale = models.BinaryField(null=True, blank=True)
    code_pin_securite = models.CharField(max_length=128, null=True, blank=True) 

    # --- STATUTS ---
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='EN POSTE')
    secteur = models.CharField(max_length=50, choices=SECTEUR_CHOICES)
    affectation = models.CharField(max_length=100) 
    est_actif = models.BooleanField(default=True)

    def __str__(self):
        return f"[{self.matricule}] {self.nom.upper()} {self.postnom}"

class Pointage(BaseAuditModel):
    STATUT_CHOICES = [
        ('PRÉSENT', 'Présent'),
        ('RETARD', 'Retard'),
        ('ABSENT', 'Absent'),
    ]
    
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='pointages')
    date_jour = models.DateField(auto_now_add=True)
    heure_arrivee = models.TimeField(null=True, blank=True)
    statut = models.CharField(max_length=10, choices=STATUT_CHOICES, default='PRÉSENT')
    methode = models.CharField(max_length=20, default='BIOMÉTRIQUE')

    class Meta:
        unique_together = ('agent', 'date_jour')


        

from django.db import models, transaction
from django.utils import timezone
from .models import Agent, BaseAuditModel  # Assure-toi que BaseAuditModel est importé

# =================================================================
# 1. GESTION DES STOCKS (Intendance)
# =================================================================

class Article(BaseAuditModel):
    CATEGORIE_CHOICES = [
        ('Alimentation', 'Alimentation & Vivres'),
        ('Médical', 'Produits Médicaux & Pharmacie'),
        ('Équipement', 'Équipements & Uniformes'),
        ('Entretien', 'Produits d\'Entretien & Hygiène'),
        ('Sécurité', 'Matériel de Sécurité'),
    ]

    nom = models.CharField(max_length=200, verbose_name="Désignation")
    prison = models.ForeignKey(
        'Prison',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='articles_stock',
    )
    categorie = models.CharField(max_length=50, choices=CATEGORIE_CHOICES, default='Alimentation')
    quantite = models.PositiveIntegerField(default=0, verbose_name="Quantité en stock")
    unite = models.CharField(max_length=20, help_text="Ex: Sacs, Boîtes, Unités, kg")
    seuil_alerte = models.PositiveIntegerField(default=10, help_text="Seuil critique de rupture")
    valeur_unitaire = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Valeur estimée en $")
    est_archive = models.BooleanField(default=False, verbose_name="Dans la corbeille")
    derniere_mise_a_jour = models.DateTimeField(auto_now=True) # Se mettra à jour automatiquement

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('prison', 'nom'),
                name='unique_stock_article_name_per_prison',
            ),
        ]

    def __str__(self):
        return f"{self.nom} ({self.quantite} {self.unite})"

class MouvementStock(BaseAuditModel):
    TYPE_CHOICES = [
        ('ENTRÉE', 'Entrée (Livraison/Ajout)'),
        ('SORTIE', 'Sortie (Distribution/Retrait)'),
    ]

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='mouvements')
    type_mouvement = models.CharField(max_length=10, choices=TYPE_CHOICES)
    quantite = models.PositiveIntegerField()
    motif = models.CharField(max_length=255, help_text="Destinataire ou Fournisseur")
    reference_document = models.CharField(max_length=100, blank=True, null=True, help_text="N° de Bon de livraison ou de sortie")
    operateur = models.CharField(max_length=100, null=True, blank=True) 

    def __str__(self):
        return f"{self.type_mouvement} - {self.article.nom} : {self.quantite}"

class HistoriqueArticle(BaseAuditModel):
    """Note : Avec BaseAuditModel, TraceurAudit fait déjà ce travail, mais conservé pour ton besoin spécifique."""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='historique_modifs')
    champ = models.CharField(max_length=100) 
    ancienne_valeur = models.TextField()
    nouvelle_valeur = models.TextField()
    operateur = models.CharField(max_length=100, default='INTENDANT')

# =================================================================
# 2. GESTION DES RESSOURCES HUMAINES (Planning & Absences)
# =================================================================

class Vacation(models.TextChoices):
    MATIN = 'MATIN', 'Matin (06h-14h)'
    APRES_MIDI = 'APRES_MIDI', 'Après-midi (14h-22h)'
    NUIT = 'NUIT', 'Nuit (22h-06h)'

class Planning(BaseAuditModel):
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='plannings')
    date = models.DateField()
    vacation = models.CharField(max_length=20, choices=Vacation.choices)
    secteur_affecte = models.CharField(max_length=100) 
    est_present = models.BooleanField(default=False)

    class Meta:
        unique_together = ('agent', 'date', 'vacation')

class Absence(BaseAuditModel):
    TYPE_CHOICES = [
        ('CONGÉ', 'Congé Annuel'),
        ('MISSION', 'Mission Officielle'),
        ('RÉCUP', 'Récupération'),
        ('MALADIE', 'Repos Médical'),
    ]
    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En Attente'),
        ('APPROUVÉ', 'Approuvé'),
        ('REFUSÉ', 'Refusé'),
    ]

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='absences')
    type_absence = models.CharField(max_length=20, choices=TYPE_CHOICES, default='CONGÉ')
    date_debut = models.DateField()
    date_fin = models.DateField()
    motif = models.TextField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='EN_ATTENTE')
    date_demande = models.DateTimeField(
    default=timezone.now
)

    class Meta:
        ordering = ['-date_demande']

    def save(self, *args, **kwargs):
        # Logique métier : Si l'absence est approuvée, on met à jour le statut de l'agent
        if self.statut == 'APPROUVÉ':
            self.agent.statut = 'CONGÉ'
            self.agent.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.type_absence} - {self.agent.nom}"
    

from django.db import models, transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
import datetime

User = get_user_model()

class Deces(BaseAuditModel): # Ou AuditMixin selon ta structure
    STATUT_CHOICES = (
        ('EN_ATTENTE', 'En attente'),
        ('VALIDE', 'Validé'),
        ('ENQUETE', 'Enquête en cours'),
    )

    detenu = models.ForeignKey('Detenu', on_delete=models.CASCADE, related_name='deces_records')
    date_deces = models.DateTimeField(default=timezone.now)
    cause = models.TextField()
    declare_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='deces_declares')
    valide_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deces_valides')
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='EN_ATTENTE')
    certificat = models.FileField(upload_to='certificats_deces/', null=True, blank=True)
    
    # 🗑️ GESTION CORBEILLE
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_deces']
        verbose_name = "Décès"

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save()

    @transaction.atomic
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_statut = None
        if not is_new:
            # On récupère l'ancien statut avant la sauvegarde
            old_statut = Deces.objects.get(pk=self.pk).statut

        super().save(*args, **kwargs)

        # 🔥 LOGIQUE CRITIQUE : Si le décès est validé
        if self.statut == 'VALIDE' and old_statut != 'VALIDE':
            detenu = self.detenu
            # Mise à jour selon tes choix STATUT_CH et etat
            detenu.statut_juridique = 'MORT'
            detenu.etat = 'DECEDE'
            # On pourrait aussi désactiver un flag is_active si tu en as un
            detenu.save()

            # Notification interne pour prévenir qu'il faut appeler la famille
            self.notifier_administration()

    def notifier_administration(self):
        from .services import NotificationService
        # On notifie le validateur ou les admins
        msg = f"Décès validé: {self.detenu.nom}. Contact urgence: {self.detenu.contact_urgence_nom} ({self.detenu.contact_urgence_tel})"
        
        # On envoie à celui qui a validé
        if self.valide_par:
            NotificationService.send(
                user=self.valide_par,
                title="ALERTE : Procédure de décès",
                message=msg,
                type="DECES"
            )

    def __str__(self):
        return f"Décès de {self.detenu.matricule} ({self.statut})"


from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Notification(models.Model):

    TYPE_CHOICES = (
        ("INFO", "Info"),
        ("DECES", "Décès"),
        ("ALERTE", "Alerte"),
        ("SECURITE", "Sécurité"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=255)
    message = models.TextField()

    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="INFO")

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title