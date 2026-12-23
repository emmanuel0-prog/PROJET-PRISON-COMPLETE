from rest_framework import serializers
from .models import EmpreinteDigitale, ReconnaissanceFaciale
from rest_framework import serializers

from core.models import Detenu


class EmpreinteSerializer(serializers.ModelSerializer):
    detenu_nom = serializers.CharField(source="detenu.nom", read_only=True)
    prison = serializers.CharField(source="detenu.prison.nom", read_only=True)

    class Meta:
        model = EmpreinteDigitale
        fields = "__all__"
        read_only_fields = ["date_enregistrement"]



class ReconnaissanceFacialeSerializer(serializers.ModelSerializer):
    # Permet d'afficher des détails sur le détenu lors de la lecture (optionnel)
    matricule_detenu = serializers.ReadOnlyField(source='detenu.matricule')
    nom_detenu = serializers.ReadOnlyField(source='detenu.nom')

    class Meta:
        model = ReconnaissanceFaciale
        fields = [
            'id', 'detenu', 'matricule_detenu', 'nom_detenu',
            'face_id', 'score_confiance', 'camera',
            'date_enregistrement', 'actif'
        ]
        read_only_fields = ['date_enregistrement']

    def validate_score_confiance(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("Le score doit être entre 0 et 100.")
        return value