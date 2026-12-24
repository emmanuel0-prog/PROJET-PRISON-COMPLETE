from unittest.mock import patch

import numpy as np
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from core.models import AffectationUtilisateur, Detenu, Prison, Province, Ville
from users.models import Permission, RolePermission

from .models import ReconnaissanceFaciale


class FacialRecognitionEstablishmentScopeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="directeur-biometrie",
            password="test-password",
            role="DIRECTEUR",
        )
        for code in ("view_detenu", "change_detenu"):
            permission, _ = Permission.objects.get_or_create(
                code=code,
                defaults={"name": code},
            )
            RolePermission.objects.get_or_create(
                role="DIRECTEUR",
                permission=permission,
            )

        province = Province.objects.create(nom="Province biométrie")
        ville = Ville.objects.create(nom="Ville biométrie", province=province)
        self.prison = self.create_prison(ville, "BIO-001")
        self.other_prison = self.create_prison(ville, "BIO-002")
        AffectationUtilisateur.objects.create(
            utilisateur=self.user,
            etablissement=self.prison,
        )
        self.own_detainee = self.create_detainee(self.prison, "Propre")
        self.other_detainee = self.create_detainee(self.other_prison, "Autre")
        ReconnaissanceFaciale.objects.create(
            detenu=self.own_detainee,
            face_id=[0.1] * 128,
        )
        ReconnaissanceFaciale.objects.create(
            detenu=self.other_detainee,
            face_id=[0.2] * 128,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_face_operations_report_unavailable_when_library_is_not_installed(self):
        image = SimpleUploadedFile(
            "visage.jpg",
            b"image",
            content_type="image/jpeg",
        )
        with patch("biometrie.views.face_recognition", None):
            enroll_response = self.client.post(
                reverse("reconnaissancefaciale-enregistrer-visage"),
                {"detenu": self.own_detainee.pk, "image": image},
                format="multipart",
            )
            identify_response = self.client.post(
                reverse("reconnaissancefaciale-identifier-detenu"),
                {
                    "image": SimpleUploadedFile(
                        "visage.jpg",
                        b"image",
                        content_type="image/jpeg",
                    )
                },
                format="multipart",
            )

        self.assertEqual(enroll_response.status_code, 503)
        self.assertEqual(identify_response.status_code, 503)

    @staticmethod
    def create_prison(ville, code):
        return Prison.objects.create(
            nom=f"Établissement {code}",
            code=code,
            adresse="Adresse de test",
            ville=ville,
            capacite=100,
            directeur="Directeur",
        )

    @staticmethod
    def create_detainee(prison, prenom):
        return Detenu.objects.create(
            prison=prison,
            nom="KABUYA",
            postnom="TEST",
            prenom=prenom,
            sexe="M",
            date_naissance="1990-01-01",
        )

    def test_list_only_returns_faces_from_assigned_establishment(self):
        self.assertEqual(
            reverse("reconnaissancefaciale-list"),
            "/api/reconnaissance-faciale/",
        )
        response = self.client.get(reverse("reconnaissancefaciale-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [row["detenu"] for row in response.data],
            [self.own_detainee.pk],
        )

    @patch("biometrie.views.face_recognition")
    def test_enrollment_rejects_another_establishment_before_processing_image(
        self,
        face_recognition,
    ):
        response = self.client.post(
            reverse("reconnaissancefaciale-enregistrer-visage"),
            {
                "detenu": self.other_detainee.pk,
                "image": SimpleUploadedFile(
                    "visage.jpg",
                    b"image",
                    content_type="image/jpeg",
                ),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 404)
        face_recognition.load_image_file.assert_not_called()
        self.assertEqual(
            ReconnaissanceFaciale.objects.filter(detenu=self.other_detainee).count(),
            1,
        )

    @patch("biometrie.views.face_recognition")
    def test_enrollment_saves_face_for_assigned_establishment(
        self,
        face_recognition,
    ):
        face_recognition.load_image_file.return_value = object()
        face_recognition.face_encodings.return_value = [np.array([0.3] * 128)]
        response = self.client.post(
            reverse("reconnaissancefaciale-enregistrer-visage"),
            {
                "detenu": self.own_detainee.pk,
                "image": SimpleUploadedFile(
                    "visage.jpg",
                    b"image",
                    content_type="image/jpeg",
                ),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.own_detainee.face.refresh_from_db()
        self.assertEqual(self.own_detainee.face.face_id, [0.3] * 128)
