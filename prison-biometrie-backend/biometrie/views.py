import numpy as np
try:
    import face_recognition
except ImportError:
    face_recognition = None
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.models import Detenu
from core.access import EstablishmentScopeMixin, scope_queryset
from .models import ReconnaissanceFaciale
from .serializers import ReconnaissanceFacialeSerializer
from users.permissions import HasDynamicPermission


class ReconnaissanceFacialeViewSet(EstablishmentScopeMixin, viewsets.ModelViewSet):
    establishment_lookup = "detenu__prison"
    permission_classes = [IsAuthenticated, HasDynamicPermission]
    queryset = ReconnaissanceFaciale.objects.select_related("detenu", "detenu__prison")
    serializer_class = ReconnaissanceFacialeSerializer

    permission_map = {
        "list": "view_detenu",
        "retrieve": "view_detenu",
        "create": "change_detenu",
        "update": "change_detenu",
        "partial_update": "change_detenu",
        "destroy": "change_detenu",
        "enregistrer_visage": "change_detenu",
        "identifier_detenu": "view_detenu",
    }

    def get_permissions(self):
        self.permission_code = self.permission_map.get(self.action, "view_detenu")
        return [permission() for permission in self.permission_classes]

    @action(detail=False, methods=['post'], url_path='enregistrer-visage')
    def enregistrer_visage(self, request):
        """
        Prend une photo, extrait le vecteur et l'associe à un détenu.
        """
        if face_recognition is None:
            return Response(
                {"error": "La reconnaissance faciale n'est pas activée sur ce serveur."},
                status=503,
            )

        detenu_id = request.data.get('detenu')
        image_file = request.FILES.get('image')

        if not image_file or not detenu_id:
            return Response({"error": "Image et ID détenu requis"}, status=400)

        detenu = scope_queryset(
            Detenu.objects.all(), request.user, "prison"
        ).filter(pk=detenu_id).first()
        if detenu is None:
            return Response({"error": "Détenu introuvable dans votre établissement."}, status=404)

        try:
            image = face_recognition.load_image_file(image_file)
            encodings = face_recognition.face_encodings(image)
        except (OSError, ValueError):
            return Response({"error": "Le fichier image est invalide."}, status=400)

        if not encodings:
            return Response({"error": "Aucun visage détecté sur l'image"}, status=400)

        vector_data = encodings[0].tolist()
        # 2. Sauvegarder en base
        ReconnaissanceFaciale.objects.update_or_create(
            detenu=detenu,
            defaults={
                'face_id': vector_data,
                'score_confiance': 100,
                'camera': request.data.get('camera', 'Mobile Terminal')
            }
        )

        return Response(
            {"message": "Empreinte faciale enregistrée avec succès"},
            status=201,
        )

    @action(detail=False, methods=['post'], url_path='identifier')
    def identifier_detenu(self, request):
        """
        Compare une photo prise en direct avec toute la base de données.
        """
        if face_recognition is None:
            return Response(
                {"error": "La reconnaissance faciale n'est pas activée sur ce serveur."},
                status=503,
            )

        image_file = request.FILES.get('image')
        if not image_file:
            return Response({"error": "Photo requise"}, status=400)

        # 1. Encoder le visage envoyé
        try:
            unknown_image = face_recognition.load_image_file(image_file)
            unknown_encodings = face_recognition.face_encodings(unknown_image)
        except (OSError, ValueError):
            return Response({"error": "Le fichier image est invalide."}, status=400)

        if len(unknown_encodings) == 0:
            return Response({"match": False, "message": "Aucun visage détecté"}, status=400)

        unknown_vec = unknown_encodings[0]

        # 2. Récupérer tous les visages connus en DB
        tous_les_visages = list(
            self.scope_establishment(
                ReconnaissanceFaciale.objects.select_related("detenu")
            ).filter(actif=True)
        )

        if not tous_les_visages:
            return Response({"match": False, "message": "Base de données faciale vide"}, status=404)

        known_encodings = [np.array(v.face_id) for v in tous_les_visages]

        # 3. Comparaison (Seuil par défaut : 0.6, plus c'est bas, plus c'est strict)
        resultats = face_recognition.compare_faces(known_encodings, unknown_vec, tolerance=0.5)
        distances = face_recognition.face_distance(known_encodings, unknown_vec)

        if True in resultats:
            # Trouver l'index du meilleur match (la distance la plus courte)
            best_match_index = np.argmin(distances)
            gagnant = tous_les_visages[best_match_index]

            # Calcul du score de confiance inversé (distance 0 = 100%)
            confiance = round((1 - distances[best_match_index]) * 100)

            return Response({
                "match": True,
                "score": confiance,
                "detenu": {
                    "id": gagnant.detenu.id,
                    "nom": gagnant.detenu.nom,
                    "matricule": gagnant.detenu.matricule,
                    "photo_url": gagnant.detenu.photo.url if gagnant.detenu.photo else None
                }
            })

        return Response({"match": False, "message": "Individu inconnu dans le système"}, status=404)