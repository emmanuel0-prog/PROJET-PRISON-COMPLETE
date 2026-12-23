import React, { useState, useRef } from "react";
import {
  Box, Paper, Typography, CircularProgress,
  Chip, useTheme, alpha, Divider, Grid, MenuItem, Select, Button, Avatar, LinearProgress, Stack
} from "@mui/material";
import {
  SecurityOutlined, PrintOutlined, AutoAwesomeOutlined,
  HistoryEduOutlined, ShieldOutlined
} from "@mui/icons-material";
import { useReactToPrint } from "react-to-print";
import { QRCodeSVG } from "qrcode.react";
import * as XLSX from "xlsx";
import api from "../../api";

// 🖼️ Images & Icônes Officielles
import sceauRdc from "../../assets/gouvernement rdc.png";
import drapeauRdc from "../../assets/rdc.png";

// 🎨 Couleurs Gouvernementales / High-Tech
const RDC_BLUE = "#003366";
const RDC_YELLOW = "#D4AF37";
const RED = "#CE1021";

const AiReports = () => {
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";
  const componentRef = useRef(null);

  // 🧠 ÉTATS GLOBAUX
  const [audience, setAudience] = useState("ministre");
  const [report, setReport] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Métadonnées de traçabilité pour le filigrane High-Tech
  const [documentId, setDocumentId] = useState("");
  const [generationDate, setGenerationDate] = useState("");
  const [verificationUrl, setVerificationUrl] = useState("");
  const [metrics, setMetrics] = useState(null);
  const [reportSha256, setReportSha256] = useState("");

  // 🖨️ DÉCLENCHEUR D'IMPRESSION HAUTE SÉCURITÉ (react-to-print)
  const handlePrint = useReactToPrint({
    contentRef: componentRef,
    documentTitle: `Rapport_IA_RDC_${audience.toUpperCase()}`,
  });

  // 🔥 EXECUTION DE LA GÉNÉRATION IA (POST ENDPOINT DJANGO)
  const handleGenerateReport = async () => {
    setLoading(true);
    setError(null);
    setReport("");

    try {
      // Rejoint ta route Django : path('generer-rapport/', ...)
      const response = await api.post("/ai/generer-rapport/", {
        destinataire: audience
      });

      if (response.data && response.data.success) {
        setReport(response.data.rapport_ia);
        setDocumentId(response.data.audit_id);
        setGenerationDate(new Date(response.data.generated_at).toLocaleString("fr-FR"));
        setVerificationUrl(response.data.verification_url);
        setMetrics(response.data.metrics);
        setReportSha256(response.data.report_sha256);
      } else {
        setError("Réponse corrompue du serveur central.");
      }
    } catch (err) {
      console.error("Erreur Moteur IA :", err);
      setError(err.response?.data?.error || "Échec de l'interconnexion avec l'agent d'intelligence artificielle.");
    } finally {
      setLoading(false);
    }
  };

  const handleExportMetrics = (format) => {
    if (!metrics) return;
    const sheet = XLSX.utils.aoa_to_sheet([
      ["Indicateur", "Valeur"],
      ...Object.entries(metrics),
    ]);
    if (format === "xlsx") {
      const workbook = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(workbook, sheet, "Indicateurs");
      XLSX.writeFile(workbook, `Rapport_RDC_${documentId}.xlsx`);
      return;
    }

    const csv = XLSX.utils.sheet_to_csv(sheet);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
    link.download = `Rapport_RDC_${documentId}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  };

  return (
    <Box p={3} className="dashboard-container">

      {/* 🏛️ HEADER MINISTÉRIEL (Parfaite réplication de ta structure) */}
      <Paper
        elevation={0}
        sx={{
          p: 3, mb: 3, borderRadius: "20px", backdropFilter: "blur(20px)",
          background: isDark ? "linear-gradient(135deg, #0a1929, #020c1b)" : "linear-gradient(135deg, #ffffff, #f5f7fa)",
          border: `1px solid ${alpha(RDC_BLUE, 0.2)}`,
          boxShadow: "0 10px 40px rgba(0,0,0,0.1)",
          display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 2
        }}
      >
        <Box display="flex" alignItems="center" gap={3}>
          <Avatar src={sceauRdc} alt="Sceau RDC" sx={{ width: 70, height: 70, bgcolor: 'transparent' }} />
          <Box>
            <Typography variant="h5" fontWeight={900} sx={{ background: `linear-gradient(45deg, ${RDC_BLUE}, ${RDC_YELLOW})`, WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
              MINISTÈRE DE LA JUSTICE ET GARDE DES SCEAUX - RDC
            </Typography>
            <Typography variant="subtitle2" fontWeight={700} color="textSecondary" sx={{ letterSpacing: 1 }}>
              CENTRE DE SYNTHÈSE STRATÉGIQUE PAR INTELLIGENCE ARTIFICIELLE
            </Typography>
          </Box>
          <Avatar src={drapeauRdc} alt="Drapeau RDC" sx={{ width: 50, height: 50, borderRadius: 1 }} />
        </Box>

        <Box display="flex" gap={2} alignItems="center">
          <Chip icon={<SecurityOutlined />} label="Haute Sécurité" sx={{ bgcolor: alpha(RDC_BLUE, 0.1), color: RDC_BLUE, fontWeight: 800, fontSize: '1rem', py: 2.5 }} />
          {report && (
            <Button
              variant="outlined"
              onClick={() => handleExportMetrics("csv")}
              sx={{ fontWeight: 700 }}
            >
              EXPORT CSV
            </Button>
          )}
          {report && (
            <Button
              variant="outlined"
              onClick={() => handleExportMetrics("xlsx")}
              sx={{ fontWeight: 700 }}
            >
              EXPORT EXCEL
            </Button>
          )}
          {report && (
            <Button
              variant="contained"
              startIcon={<PrintOutlined />}
              onClick={handlePrint}
              sx={{ bgcolor: RED, color: '#fff', fontWeight: 700, borderRadius: '10px', px: 3, py: 1.5, '&:hover': { bgcolor: alpha(RED, 0.8) } }}
            >
              IMPRIMER LE RAPPORT
            </Button>
          )}
        </Box>
      </Paper>

      <Grid container spacing={3}>
        {/* ================= 🎛️ COIN PARAMÈTRES & PROTOCOLES (GAUCHE - lg=4) ================= */}
        <Grid item xs={12} lg={4}>
          {/* Panneau de configuration principal */}
          <Paper sx={{ p: 3, mb: 3, borderRadius: "16px", border: `1px solid ${alpha(RDC_BLUE, 0.1)}` }}>
            <Typography fontWeight={900} variant="h6" mb={2} display="flex" alignItems="center" gap={1}>
              <ShieldOutlined color="primary" /> Ciblage Institutionnel
            </Typography>

            <Box sx={{ mb: 3 }}>
              <Typography variant="caption" fontWeight={700} color="textSecondary" display="block" mb={1}>
                DESTINATAIRE DU RAPPORT RAPIDE
              </Typography>
              <Select
                fullWidth
                size="small"
                value={audience}
                onChange={(e) => setAudience(e.target.value)}
                sx={{ borderRadius: "10px", fontWeight: 700 }}
              >
                <MenuItem value="ministre">CABINET DE MONSIEUR LE MINISTRE (MACRO)</MenuItem>
                <MenuItem value="directeur">DIRECTION GÉNÉRALE DES PRISONS (OPÉRATIONNEL)</MenuItem>
              </Select>
            </Box>

            <Button
              variant="contained"
              fullWidth
              startIcon={loading ? <CircularProgress size={20} color="inherit" /> : <AutoAwesomeOutlined />}
              onClick={handleGenerateReport}
              disabled={loading}
              sx={{
                bgcolor: RDC_BLUE,
                color: '#fff',
                fontWeight: 700,
                borderRadius: '10px',
                py: 1.5,
                '&:hover': { bgcolor: '#005bb5' }
              }}
            >
              {loading ? "COMPILATION DU MOTEUR..." : "LANCER L'ANALYSE IA"}
            </Button>
          </Paper>

          <Paper sx={{ p: 3, borderRadius: "16px", border: `1px solid ${alpha(RDC_BLUE, 0.1)}` }}>
            <Typography fontWeight={900} mb={1}>
              Traçabilité des rapports
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Chaque rapport généré est inscrit dans le registre d'audit et possède un lien de vérification vérifiable par QR code.
            </Typography>
          </Paper>
        </Grid>

        {/* ================= 📝 APERÇU SÉCURISÉ ET IMPRESSION (DROITE - lg=8) ================= */}
        <Grid item xs={12} lg={8}>
          {report ? (
            <Paper
              elevation={4}
              sx={{
                p: "40px",
                borderRadius: "16px",
                backgroundColor: "#fff",
                color: "#000",
                border: `1px solid ${alpha(RDC_BLUE, 0.1)}`,
                fontFamily: "'Times New Roman', Times, serif" // Style typographie officielle
              }}
            >
              {/* CONTAINER CAPTURÉ POUR L'IMPRESSION PHYSIQUE */}
              <Box ref={componentRef} sx={{ p: "10px" }}>

                {/* EN-TÊTE D'ÉTAT SÉCURISÉ */}
                <Box display="flex" justifyContent="space-between" alignItems="center" sx={{ mb: 4 }}>
                  <Box textAlign="center" width="220px">
                    <img src={sceauRdc} alt="Sceau RDC" style={{ width: "65px", height: "auto" }} />
                    <Typography variant="body2" fontWeight="bold" sx={{ mt: 1, fontSize: "11px", lineHeight: 1.2, color: "#000" }}>
                      République Démocratique du Congo<br />
                      Ministère de la Justice et Garde des Sceaux<br />
                      Secrétariat Général à la Justice<br />
                      Direction des Services Pénitentiaires
                    </Typography>
                  </Box>

                  <Box textAlign="right">
                    <img src={drapeauRdc} alt="Drapeau RDC" style={{ width: "50px", height: "auto" }} />
                    <Typography variant="body2" sx={{ fontSize: "12px", color: "#333", mt: 1, fontWeight: 700 }}>
                      Référence : {documentId}<br />
                      Généré le: {generationDate}
                    </Typography>
                  </Box>
                </Box>

                <Divider sx={{ mb: 3, borderBottomWidth: 2, borderColor: "#000" }} />

                {/* TITRE DU DOCUMENT */}
                <Typography variant="h4" align="center" fontWeight="bold" sx={{ mb: 4, textTransform: "uppercase", letterSpacing: 1, color: "#000" }}>
                  Rapport de Synthèse IA : {audience === "ministre" ? "Analyse Stratégique Cabinet" : "Exploitation Opérationnelle"}
                </Typography>

                {/* TEXTE DU RAPPORT EXTRACTÉ */}
                <Box sx={{ whiteSpace: "pre-wrap", fontSize: "15px", lineHeight: 1.8, textAlign: "justify", mb: 5, color: "#000" }}>
                  {report}
                </Box>

                {/* VÉRIFICATION NUMÉRIQUE ET SIGNATURE */}
                <Box display="flex" justifyContent="space-between" alignItems="flex-end" sx={{ mt: 6, pt: 4, pageBreakInside: "avoid" }}>
                  <Box>
                    <Typography variant="body2" fontWeight="bold" sx={{ mb: 1, fontSize: "11px", color: "#000" }}>
                      🔒 VALIDATION PAR EMPREINTE CRYPTOGRAPHIQUE
                    </Typography>
                    <QRCodeSVG value={verificationUrl} size={80} />
                    <Typography variant="caption" display="block" sx={{ color: "#444", mt: 0.5, fontSize: "10px" }}>
                      Vérifier l'empreinte SHA-256 : {reportSha256}
                    </Typography>
                  </Box>

                  <Box textAlign="center" sx={{ pr: 3 }}>
                    <Typography variant="body1" fontWeight="bold" sx={{ textDecoration: "underline", mb: 8, color: "#000" }}>
                      {audience === "ministre" ? "Pour le Ministre d'État, Garde des Sceaux" : "Pour le Secrétariat Général aux Affaires Pénitentiaires"}
                    </Typography>
                    <Typography variant="body2" sx={{ fontStyle: "italic", color: "#333", fontSize: "12px" }}>
                      Cachet Électronique Centralisé
                    </Typography>
                  </Box>
                </Box>

              </Box>
            </Paper>
          ) : (
            /* PANNEAU D'ATTENTE OU CHARGEMENT */
            <Paper
              variant="outlined"
              sx={{
                p: 6,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                borderRadius: "16px",
                minHeight: "480px",
                borderStyle: "dashed",
                borderColor: alpha(RDC_BLUE, 0.3)
              }}
            >
              {loading ? (
                <Stack spacing={2} alignItems="center">
                  <CircularProgress size={60} sx={{ color: RDC_BLUE }} />
                  <Typography variant="h6" color="textSecondary" fontWeight={700}>
                    Traitement des métriques réelles PostgreSQL et rédaction de l'IA...
                  </Typography>
                  <Box width="300px">
                    <LinearProgress sx={{ borderRadius: 4, height: 6 }} />
                  </Box>
                </Stack>
              ) : (
                <Stack spacing={2} alignItems="center" sx={{ textAlign: "center" }}>
                  <HistoryEduOutlined sx={{ fontSize: 80, color: alpha(RDC_BLUE, 0.15) }} />
                  <Typography variant="h5" fontWeight={800} color="textSecondary">
                    Aucun Rapport Généré
                  </Typography>
                  <Typography variant="body2" color="textSecondary" sx={{ maxWidth: "420px", fontWeight: 600 }}>
                    Sélectionnez l'instance hiérarchique concernée à gauche, puis initialisez le calcul sécurisé pour matérialiser le document officiel.
                  </Typography>
                </Stack>
              )}
            </Paper>
          )}
        </Grid>
      </Grid>
    </Box>
  );
};

export default AiReports;