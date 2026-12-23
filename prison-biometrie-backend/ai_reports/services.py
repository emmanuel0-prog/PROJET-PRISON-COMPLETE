import os
import datetime
import logging
from django.conf import settings
from django.db.models import Count, Q, Sum
from django.utils import timezone
from core.models import (
    Deces,
    Detenu,
    MouvementExterieur,
    Consultation,
    DocumentEcrou,
    DossierJudiciaire,
    Liberation,
    Prison,
)

logger = logging.getLogger(__name__)

class PrisonReportingAI:
    def __init__(self):
        """
        Initialisation et configuration globale du SDK Gemini.
        S'assurer que GEMINI_API_KEY est défini dans votre fichier settings.py.
        """
        import google.generativeai as genai

        self.genai = genai
        self.genai.configure(api_key=settings.GEMINI_API_KEY)

    def _collect_monthly_metrics(self, prison_id=None):
        """
        Extrait les indicateurs réels de la BDD pour le mois en cours
        en se basant sur la structure de vos modèles.
        """
        now = timezone.now()
        start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        active_statuses = (
            "PREVENU",
            "DETENU_PREVENTIF",
            "CONDAMNE",
            "CONDAMNE_PREVENTIF",
        )
        detainees = Detenu.objects.filter(
            est_supprime=False,
            statut_juridique__in=active_statuses,
        )
        prisons = Prison.objects.all()
        if prison_id is not None:
            detainees = detainees.filter(prison_id=prison_id)
            prisons = prisons.filter(pk=prison_id)

        # 1. Statistiques générales de la population carcérale
        total_detenus = detainees.count()
        prevenus = detainees.filter(
            statut_juridique__in=("PREVENU", "DETENU_PREVENTIF")
        ).count()
        condamnes = detainees.filter(
            statut_juridique__in=("CONDAMNE", "CONDAMNE_PREVENTIF")
        ).count()
        presents = detainees.filter(etat='PRÉSENT').count()
        absents = detainees.filter(etat='ABSENT').count()
        hommes = detainees.filter(sexe='M').count()
        femmes = detainees.filter(sexe='F').count()
        today = timezone.localdate()
        try:
            age_limit = today.replace(year=today.year - 18)
        except ValueError:
            age_limit = today.replace(year=today.year - 18, day=28)
        mineurs = detainees.filter(date_naissance__gt=age_limit).count()
        capacite = prisons.aggregate(total=Sum("capacite"))["total"] or 0
        taux_occupation = round(total_detenus / capacite * 100, 1) if capacite else 0
        population_par_province = list(
            prisons.values("ville__province__nom").annotate(
                etablissements=Count("pk"),
                capacite=Sum("capacite"),
                population=Count(
                    "detenu",
                    filter=Q(
                        detenu__est_supprime=False,
                        detenu__statut_juridique__in=active_statuses,
                    ),
                ),
            ).order_by("ville__province__nom")
        )

        # Correction de l'enrôlement biométrique (champ valide : 'empreinte')
        avec_bio = detainees.filter(biometrie__isnull=False).count()
        couverture_bio = round((avec_bio / total_detenus * 100), 1) if total_detenus > 0 else 0

        # 2. Alertes juridiques (Documents d'écrou proches de l'expiration / ODP sous 48h)
        limite_expiration = today + datetime.timedelta(days=2)
        documents = DocumentEcrou.objects.filter(
            est_archive=False,
            type_document='ODP',
            date_expiration__isnull=False,
            date_expiration__gte=today,
            date_expiration__lte=limite_expiration,
        )
        mouvements = MouvementExterieur.objects.filter(
            heure_sortie__gte=start_of_month, is_deleted=False
        )
        liberations = Liberation.objects.filter(
            date_liberation__gte=start_of_month.date()
        )
        consultations = Consultation.objects.filter(date_creation__gte=start_of_month)
        entrees = Detenu.objects.filter(
            est_supprime=False,
            date_entree__gte=start_of_month.date(),
        )
        deces = Deces.objects.filter(date_deces__gte=start_of_month)
        if prison_id is not None:
            documents = documents.filter(detenu__prison_id=prison_id)
            mouvements = mouvements.filter(detenu__prison_id=prison_id)
            liberations = liberations.filter(detenu__prison_id=prison_id)
            consultations = consultations.filter(detenu__prison_id=prison_id)
            entrees = entrees.filter(prison_id=prison_id)
            deces = deces.filter(detenu__prison_id=prison_id)
        alertes_ecrou = documents.count()

        # 3. Flux et mouvements du mois
        mouvements_du_mois = mouvements.count()
        actuellement_hors_murs = MouvementExterieur.objects.filter(
            statut='HORS MURS', is_deleted=False,
            **({"detenu__prison_id": prison_id} if prison_id is not None else {}),
        ).count()
        liberations_mois = liberations.count()
        echeances_peine_30j = DossierJudiciaire.objects.filter(
            detenu__in=detainees.filter(statut_juridique="CONDAMNE"),
            date_expiration_peine__gte=today,
            date_expiration_peine__lte=today + datetime.timedelta(days=30),
        ).count()

        # 4. Situation sanitaire
        consultations_mois = consultations.count()

        return {
            "mois": now.strftime("%B %Y"),
            "etablissement_id": prison_id,
            "total_detenus": total_detenus,
            "prevenus": prevenus,
            "condamnes": condamnes,
            "hommes": hommes,
            "femmes": femmes,
            "mineurs": mineurs,
            "capacite_totale": capacite,
            "taux_occupation_pourcentage": taux_occupation,
            "ratio_prevenus_pourcentage": round(
                prevenus / total_detenus * 100, 1
            ) if total_detenus else 0,
            "population_par_province": population_par_province,
            "ecrous_mois": entrees.count(),
            "deces_mois": deces.count(),
            "presents": presents,
            "absents": absents,
            "couverture_biometrique_pourcentage": couverture_bio,
            "alertes_ecrou_48h": alertes_ecrou,
            "mouvements_securite_mois": mouvements_du_mois,
            "actuellement_hors_murs": actuellement_hors_murs,
            "liberations_mois": liberations_mois,
            "echeances_peine_a_verifier_30j": echeances_peine_30j,
            "consultations_medicales_mois": consultations_mois,
        }

    def generate_report(self, target_audience: str, prison_id=None) -> str:
        """
        Génère le rapport mensuel via Gemini adapté selon l'audience (ministre ou directeur).
        Active un mode de secours robuste si les quotas de l'API sont atteints ou indisponibles.
        """
        metrics = self._collect_monthly_metrics(prison_id=prison_id)
        self.last_metrics = metrics

        # Consigne stricte pour interdire les astérisques et le formatage Markdown
        instruction_texte_brut = (
            " \nEXIGENCE CRITIQUE : Rédigez l'intégralité du rapport en TEXTE BRUT standard. "
            "N'utilisez JAMAIS de caractères de formatage Markdown. "
            "Interdiction absolue d'utiliser des astérisques (pas de ** ni de *). "
            "Pour structurer le document, utilisez des sauts de ligne, des espaces, "
            "des titres en MAJUSCULES et des tirets simples (-) pour vos listes."
        )

        if target_audience == "ministre":
            system_prompt = (
                "Vous êtes l'IA d'Analyse Stratégique du Ministère de la Justice de la RDC (Haute Sécurité). "
                "Votre rôle est de rédiger un rapport mensuel officiel, formel et analytique destiné au Ministre. "
                "Mettez l'accent sur les indicateurs macro : taux de détention préventive (prévenus vs condamnés), "
                "risques légaux (alertes sur les titres de détention expirant), conformité biométrique et gestion des flux. "
                "Le ton doit être hautement administratif, rigoureux, neutre et axé sur les décisions politiques et budgétaires."
                f"{instruction_texte_brut}"
            )
            user_prompt = f"Rédigez le rapport ministériel officiel pour le mois de {metrics['mois']}. Données de la base de données : {metrics}"

        elif target_audience == "directeur":
            system_prompt = (
                "Vous êtes l'IA d'Assistance Opérationnelle pour le Directeur d'une prison de Haute Sécurité en RDC. "
                "Votre rôle est de rédiger un compte-rendu de gestion interne axé sur l'exploitation, la sécurité au quotidien et la logistique. "
                "Mettez l'accent sur la présence effective, la situation sanitaire (consultations), les mouvements hors-murs en cours "
                "et la gestion des risques immédiats au sein des pavillons. Le ton doit être direct, militaire/commandement, pragmatique."
                f"{instruction_texte_brut}"
            )
            user_prompt = f"Rédigez le rapport opérationnel de direction pour le mois de {metrics['mois']}. Données de la base de données : {metrics}"
        else:
            raise ValueError("Audience non valide. Choisissez 'ministre' ou 'directeur'.")

        try:
            # Conservation de votre modèle gemini-2.5-flash fonctionnel
            model = self.genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                system_instruction=system_prompt,
                generation_config={"temperature": 0.1} # Température basse pour assurer la discipline du format
            )

            # Appel à l'API Gemini
            response = model.generate_content(user_prompt)

            # Nettoyage de sécurité final : supprime radicalement toute astérisque oubliée par l'IA
            return response.text.replace("*", "")

        except Exception as e:
            # 🛡️ MODE SECOURS DYNAMIQUE TEXTE BRUT : Sans aucune astérisque ni hashtag
            error_msg = str(e).lower()
            if "quota" in error_msg or "429" in error_msg or "exhausted" in error_msg:
                logger.warning("Quota du fournisseur IA atteint; utilisation du rapport de secours.")

                if target_audience == "ministre":
                    return f"""RÉPUBLIQUE DÉMOCRATIQUE DU CONGO
MINISTÈRE DE LA JUSTICE — CABINET DU MINISTRE
RAPPORT STRATÉGIQUE MENSUEL : {metrics['mois']}

Note de synthèse à l'attention de Son Excellence Monsieur le Ministre d'État.

1. SITUATION GLOBALE DE LA POPULATION CARCÉRALE
   - Effectif total configuré en base : {metrics['total_detenus']} détenus écroués.
   - Prévenus (Détention préventive) : {metrics['prevenus']} individus.
   - Condamnés : {metrics['condamnes']} individus.
   Analyse : Le ratio de détention préventive nécessite une accélération des traitements judiciaires.

2. SÉCURISATION ET COUVERTURE BIOMÉTRIQUE
   - Taux d'enrôlement biométrique actuel : {metrics['couverture_biometrique_pourcentage']}% des effectifs.
   - Les profils sans empreinte font l'objet d'un rattrapage prioritaire par les brigades mobiles.

3. ALERTES JURIDIQUES ET ORDRES DE LIBÉRATION (48H)
   - Alertes critiques détectées (ODP proches échéance) : {metrics['alertes_ecrou_48h']} dossiers sous surveillance.

4. MOUVEMENTS ET FLUX DU MOIS
   - Mouvements extérieurs enregistrés : {metrics['mouvements_securite_mois']} transferts/escortes.
   - Détenus actuellement hors-murs : {metrics['actuellement_hors_murs']}.
   - Libérations effectives actées ce mois : {metrics['liberations_mois']}.

Document généré automatiquement en mode secours. Aucune signature électronique n'est apposée."""

                else:
                    return f"""RAPPORT OPÉRATIONNEL DE DIRECTION — {metrics['mois']}
SÉCURITÉ ET EXPLOITATION INTERNE

1. SITUATION DES EFFECTIFS EFFECTIFS
   - Présents au sein des pavillons : {metrics['presents']}
   - Absents (Hôpitaux, Tribunaux, Corvées) : {metrics['absents']}
   - Actuels hors-murs : {metrics['actuellement_hors_murs']}

2. SUIVI SANITAIRE ET LOGISTIQUE
   - Consultations médicales enregistrées (Mois) : {metrics['consultations_medicales_mois']} visites à l'infirmerie.

3. CONSIGNES DE SÉCURITÉ IMMÉDIATES
   - Maintenir la vigilance sur les {metrics['alertes_ecrou_48h']} alertes de détention pour éviter les détentions arbitraires.
   - Traiter en priorité les dossiers d'enrôlement biométrique manquants.

Généré par le Système d'Assistance Opérationnelle (Mode Secours)."""

            raise RuntimeError("Le fournisseur IA n'a pas pu générer le rapport.") from e