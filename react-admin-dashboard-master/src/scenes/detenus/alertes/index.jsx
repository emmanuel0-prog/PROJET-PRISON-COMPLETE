import React, { useState, useEffect } from "react";
import { 
  Box, Typography, Paper, Table, TableBody, TableCell, Grid,
  TableContainer, TableHead, TableRow, Chip, Button, 
  CircularProgress, Stack, alpha, TextField, MenuItem, Alert, useTheme
} from "@mui/material";
import { 
  NotificationImportantOutlined, 
  HistoryOutlined,
  DescriptionOutlined,
  FilterListOutlined
} from "@mui/icons-material";
import { useNavigate } from "react-router-dom";
import jsPDF from "jspdf";
import "jspdf-autotable";
import api from "../../../api";

// COULEURS OFFICIELLES RDC
const RDC_RED = "#CE1021";
const RDC_BLUE = "#007FFF";
const RDC_YELLOW = "#F7D618";
const localDate = (offsetDays = 0) => {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
};

const AlertesEcheances = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  
  // ÉTATS
  const [alertes, setAlertes] = useState([]);
  const [parquets, setParquets] = useState([]);
  const [filtreParquet, setFiltreParquet] = useState("TOUS");
  const [loading, setLoading] = useState(true);
  const [dateDebut, setDateDebut] = useState(() => localDate(-30));
  const [dateFin, setDateFin] = useState(() => localDate(2));
  const [recherche, setRecherche] = useState("");
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    let active = true;
    const fetchData = async () => {
      setLoading(true);
      setLoadError("");
      try {
        const [resAlertes, resParquets] = await Promise.all([
          api.get("/documents-ecrou/", {
            params: {
              type_document: "ODP",
              proche_expiration: "true",
              date_debut: dateDebut,
              date_fin: dateFin,
            },
          }),
          api.get("/parquets/")
        ]);
        const asList = (data) => Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];
        if (active) {
          setAlertes(asList(resAlertes.data).sort((a, b) => new Date(a.date_expiration) - new Date(b.date_expiration)));
          setParquets(asList(resParquets.data));
        }
      } catch (error) {
        console.error("Erreur de chargement", error);
        if (active) setLoadError("Le chargement des échéances a échoué. Vérifiez la connexion et les dates sélectionnées.");
      } finally {
        if (active) setLoading(false);
      }
    };
    fetchData();
    return () => { active = false; };
  }, [dateDebut, dateFin]);

  const alertesFiltrees = alertes.filter((doc) => {
    const matchesParquet = filtreParquet === "TOUS" || String(doc.parquet_emetteur) === String(filtreParquet);
    const query = recherche.trim().toLocaleLowerCase("fr");
    const matchesSearch = !query || [
      doc.detenu_nom_complet,
      doc.detenu_matricule,
      doc.numero_document,
      doc.parquet_nom,
    ].some((value) => String(value || "").toLocaleLowerCase("fr").includes(query));
    return matchesParquet && matchesSearch;
  });
  const enRetard = alertesFiltrees.filter((doc) => new Date(`${doc.date_expiration}T00:00:00`) < new Date(new Date().toDateString())).length;
  const echeanceProche = alertesFiltrees.filter((doc) => {
    const days = Math.ceil((new Date(`${doc.date_expiration}T00:00:00`) - new Date(new Date().toDateString())) / 86400000);
    return days >= 0 && days <= 2;
  }).length;

  // FONCTION DE GÉNÉRATION PDF (FORMAT OFFICIEL)
  const genererPDF = () => {
    const doc = new jsPDF('l', 'mm', 'a4'); // Mode Paysage
    const dateGen = new Date().toLocaleDateString("fr-FR");
    const nomParquet = filtreParquet === "TOUS" ? "TOUS LES PARQUETS" : parquets.find(p => p.id === filtreParquet)?.nom;

    // Entête RDC
    doc.setFontSize(10);
    doc.text("RÉPUBLIQUE DÉMOCRATIQUE DU CONGO", 148, 12, { align: "center" });
    doc.text("MINISTÈRE DE LA JUSTICE", 148, 17, { align: "center" });
    doc.text("ADMINISTRATION PÉNITENTIAIRE", 148, 22, { align: "center" });
    doc.line(110, 24, 186, 24);

    // Titre
    doc.setFontSize(16);
    doc.setFont("helvetica", "bold");
    doc.text(`BORDEREAU D'ALERTE : ${nomParquet}`, 148, 35, { align: "center" });

    // Table
    const rows = alertesFiltrees.map(item => [
      (item.detenu_nom_complet || "IDENTITÉ INCONNUE").toUpperCase(),
      item.numero_document,
      item.parquet_nom || "Non spécifié",
      new Date(item.date_expiration).toLocaleString("fr-FR"),
      new Date(`${item.date_expiration}T00:00:00`) < new Date(new Date().toDateString()) ? "EXPIRÉ" : "À RÉGULARISER"
    ]);

    doc.autoTable({
      startY: 45,
      head: [['NOM ET POSTNOM DU DÉTENU', 'N° ODP', 'PARQUET', 'EXPIRATION', 'OBSERVATION']],
      body: rows,
      headStyles: { fillColor: [206, 16, 33] },
      styles: { fontSize: 9 }
    });

    // Signature
    const finalY = doc.lastAutoTable.finalY + 15;
    doc.text("Le Greffier Titulaire,", 230, finalY);
    doc.rect(225, finalY + 5, 50, 20); // Cadre signature

    doc.save(`ALERTE_ODP_${dateGen}.pdf`);
  };

  // CALCUL DE L'URGENCE POUR LE STYLE
  const getUrgencyInfo = (dateExp) => {
    const days = Math.ceil((new Date(`${dateExp}T00:00:00`) - new Date(new Date().toDateString())) / 86400000);
    if (days < 0) return { label: "ÉCHÉANCE DÉPASSÉE", color: RDC_RED, bg: alpha(RDC_RED, 0.12) };
    if (days === 0) return { label: "ÉCHÉANCE DU JOUR", color: "#fff", bg: RDC_RED };
    if (days <= 2) return { label: `${days} JOUR(S)`, color: "#6A4D00", bg: alpha(RDC_YELLOW, 0.35) };
    return { label: `${days} JOURS`, color: theme.palette.text.primary, bg: alpha(RDC_BLUE, 0.1) };
  };

  if (loading) return <Box sx={{ display: 'flex', justifyContent: 'center', mt: 10 }}><CircularProgress /></Box>;

  return (
    <Box sx={{ p: { xs: 2, md: 4 }, bgcolor: "background.default", minHeight: "100vh" }}>
      
      {/* HEADER & ACTIONS */}
      <Stack direction={{ xs: "column", md: "row" }} justifyContent="space-between" alignItems={{ xs: "stretch", md: "center" }} spacing={2} sx={{ mb: 3 }}>
        <Box>
          <Typography variant="h4" fontWeight={900} sx={{ color: RDC_RED, display: 'flex', alignItems: 'center', gap: 2 }}>
            <NotificationImportantOutlined fontSize="large" /> ALERTES ODP
          </Typography>
          <Typography variant="body1" color="textSecondary" fontWeight={600}>
            Délais de détention préventive arrivant à échéance
          </Typography>
        </Box>

        <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
          <TextField
            select
            size="small"
            label="FILTRER PAR PARQUET"
            value={filtreParquet}
            onChange={(e) => setFiltreParquet(e.target.value)}
            sx={{ minWidth: 200 }}
            InputProps={{ startAdornment: <FilterListOutlined sx={{ mr: 1, color: "gray" }} /> }}
          >
            <MenuItem value="TOUS">Tous les Parquets</MenuItem>
            {parquets.map(p => <MenuItem key={p.id} value={p.id}>{p.nom}</MenuItem>)}
          </TextField>

          <TextField
            size="small"
            type="date"
            label="Du"
            value={dateDebut}
            onChange={(event) => setDateDebut(event.target.value)}
            InputLabelProps={{ shrink: true }}
          />
          <TextField
            size="small"
            type="date"
            label="Au"
            value={dateFin}
            onChange={(event) => setDateFin(event.target.value)}
            InputLabelProps={{ shrink: true }}
          />
          <Button 
            variant="contained" 
            onClick={genererPDF}
            startIcon={<DescriptionOutlined />}
            disabled={alertesFiltrees.length === 0}
            sx={{ bgcolor: RDC_BLUE, borderRadius: 1, fontWeight: 800, px: 3 }}
          >
            IMPRIMER BORDEREAU
          </Button>
        </Stack>
      </Stack>

      {loadError && <Alert severity="error" sx={{ mb: 2 }}>{loadError}</Alert>}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} sm={4}>
          <Paper sx={{ p: 2, borderLeft: `4px solid ${RDC_RED}` }}>
            <Typography variant="caption" color="text.secondary">ÉCHÉANCES DÉPASSÉES</Typography>
            <Typography variant="h4" fontWeight={800}>{enRetard}</Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} sm={4}>
          <Paper sx={{ p: 2, borderLeft: `4px solid ${RDC_YELLOW}` }}>
            <Typography variant="caption" color="text.secondary">À ÉCHÉANCE SOUS 48 H</Typography>
            <Typography variant="h4" fontWeight={800}>{echeanceProche}</Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} sm={4}>
          <Paper sx={{ p: 2, borderLeft: `4px solid ${RDC_BLUE}` }}>
            <Typography variant="caption" color="text.secondary">DOSSIERS DANS LA PÉRIODE</Typography>
            <Typography variant="h4" fontWeight={800}>{alertesFiltrees.length}</Typography>
          </Paper>
        </Grid>
      </Grid>
      <TextField
        fullWidth
        size="small"
        label="Rechercher un détenu, matricule, référence ou parquet"
        value={recherche}
        onChange={(event) => setRecherche(event.target.value)}
        sx={{ mb: 2 }}
      />

      {/* TABLEAU */}
      <TableContainer component={Paper} sx={{ borderRadius: 2, border: "1px solid", borderColor: "divider", boxShadow: "none" }}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>DÉTENU</TableCell>
              <TableCell>RÉFÉRENCE ODP</TableCell>
              <TableCell>PARQUET</TableCell>
              <TableCell>ÉCHÉANCE</TableCell>
              <TableCell>URGENCE</TableCell>
              <TableCell align="right">ACTION</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {alertesFiltrees.length === 0 ? (
              <TableRow><TableCell colSpan={6} align="center" sx={{ py: 8 }}>Aucun dossier en alerte pour ce filtre.</TableCell></TableRow>
            ) : (
              alertesFiltrees.map((doc) => {
                const urgency = getUrgencyInfo(doc.date_expiration);
                return (
                  <TableRow key={doc.id} hover>
                    <TableCell>
                      <Typography variant="body2" fontWeight={800}>{(doc.detenu_nom_complet || "IDENTITÉ INCONNUE").toUpperCase()}</Typography>
                      <Typography variant="caption" color="textSecondary">Matricule: {doc.detenu_matricule}</Typography>
                    </TableCell>
                    <TableCell sx={{ fontWeight: 700 }}>{doc.numero_document}</TableCell>
                    <TableCell>{doc.parquet_nom || "N/A"}</TableCell>
                    <TableCell>
                      <Typography variant="body2" fontWeight={800} color={urgency.bg === RDC_RED ? RDC_RED : "inherit"}>
                        {new Date(`${doc.date_expiration}T00:00:00`).toLocaleDateString('fr-FR')}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={urgency.label}
                        sx={{ bgcolor: urgency.bg, color: urgency.color, fontWeight: 800, minWidth: 140 }}
                      />
                    </TableCell>
                    <TableCell align="right">
                      <Button 
                        size="small" 
                        variant="contained" 
                        onClick={() => navigate(`/detenus/juridique/${doc.detenu}`)}
                        sx={{ bgcolor: RDC_BLUE, fontWeight: 900, borderRadius: 0 }}
                      >
                        RÉGULARISER
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <Box mt={3} display="flex" alignItems="center" gap={1}>
        <HistoryOutlined fontSize="small" color="disabled" />
        <Typography variant="caption" color="textSecondary">Mise à jour automatique : {new Date().toLocaleTimeString()}</Typography>
      </Box>
    </Box>
  );
};

export default AlertesEcheances;