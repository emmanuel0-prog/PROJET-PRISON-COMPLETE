import React, { useState, useEffect } from "react";
import {
  Box, Typography, useTheme, alpha, Button, Grid, Stack, Paper,
  IconButton, Chip, CircularProgress, Dialog, DialogTitle,
  DialogContent, TextField, Snackbar, Alert, Avatar
} from "@mui/material";
import {
  Refresh, AddOutlined, EditOutlined, DeleteSweepOutlined,
  LocationOnOutlined, SupervisorAccountOutlined, CorporateFareOutlined,
  NumbersOutlined, CloseOutlined, SaveOutlined, ShieldOutlined
} from "@mui/icons-material";
import { DataGrid, frFR, GridToolbarQuickFilter, GridToolbarContainer } from "@mui/x-data-grid";

import api from "../../api";

// Imports des Assets (Sceau et Drapeau)
import sceauRdc from "../../assets/gouvernement rdc.png";
import drapeauRdc from "../../assets/rdc.png";

// Couleurs Officielles RDC
const DRC_BLUE = "#007FFF";
const DRC_YELLOW = "#F7D618";
const DRC_RED = "#CE1021";
const API_URL = "/prisons/";

const PrisonManager = () => {
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";
  const bc = isDark ? "#fff" : "#000";
  const inv = isDark ? "#000" : "#fff";

  // États
  const [prisons, setPrisons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [openModal, setOpenModal] = useState(false);
  const [currentPrison, setCurrentPrison] = useState(null); // null = Ajout, {data} = Edition
  const [toast, setToast] = useState({ open: false, message: "", severity: "success" });

  // Formulaire
  const [formData, setFormData] = useState({
    nom: "", code: "", adresse: "", capacite: "", directeur: "Cadre Pénitentiaire à désigner", ville: 1
  });

  const showToast = (msg, sev = "success") => setToast({ open: true, message: msg, severity: sev });

  // --- ACTIONS API ---
  const fetchPrisons = async () => {
    setLoading(true);
    try {
      const res = await api.get(API_URL);
      setPrisons(res.data);
    } catch (err) {
      showToast("Erreur de connexion au serveur", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchPrisons(); }, []);

  const handleOpenModal = (prison = null) => {
    if (prison) {
      setCurrentPrison(prison);
      setFormData(prison);
    } else {
      setCurrentPrison(null);
      setFormData({ nom: "", code: "", adresse: "", capacite: "", directeur: "Cadre Pénitentiaire à désigner", ville: 1 });
    }
    setOpenModal(true);
  };

  const handleSave = async () => {
    try {
      if (currentPrison) {
        await api.put(`${API_URL}${currentPrison.id}/`, formData);
        showToast("Établissement mis à jour avec succès");
      } else {
        await api.post(API_URL, formData);
        showToast("Nouvel établissement enregistré");
      }
      setOpenModal(false);
      fetchPrisons();
    } catch (err) {
      showToast("Erreur lors de l'enregistrement", "error");
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm("Êtes-vous sûr de vouloir supprimer cet établissement de la carte pénitentiaire ?")) {
      try {
        await api.delete(`${API_URL}${id}/`);
        showToast("Établissement supprimé", "warning");
        fetchPrisons();
      } catch (err) {
        showToast("Erreur de suppression", "error");
      }
    }
  };

  // --- CONFIGURATION TABLEAU ---
  const CustomToolbar = () => (
    <GridToolbarContainer sx={{ p: 2, display: 'flex', justifyContent: 'space-between', borderBottom: `1px solid ${alpha(bc, 0.1)}` }}>
      <GridToolbarQuickFilter
        sx={{
          width: 300,
          "& .MuiInputBase-root": { fontFamily: 'monospace', fontWeight: 'bold' }
        }}
        placeholder="Rechercher (Code, Nom...)"
      />
      <Button
        variant="contained"
        startIcon={<AddOutlined />}
        onClick={() => handleOpenModal()}
        sx={{
          bgcolor: DRC_BLUE,
          color: "#fff",
          fontWeight: 900,
          borderRadius: 1,
          boxShadow: `0 4px 14px 0 ${alpha(DRC_BLUE, 0.39)}`,
          "&:hover": { bgcolor: "#005bb7" }
        }}
      >
        Inscrire une Prison
      </Button>
    </GridToolbarContainer>
  );

  const columns = [
    {
      field: "code",
      headerName: "CODE MATRICULE",
      width: 140,
      renderCell: (p) => (
        <Box sx={{ bgcolor: alpha(DRC_BLUE, 0.1), px: 1, py: 0.5, borderRadius: 1, border: `1px solid ${alpha(DRC_BLUE, 0.3)}` }}>
          <Typography variant="caption" fontWeight={900} fontFamily="monospace" sx={{ color: isDark ? "#66B2FF" : DRC_BLUE }}>
            {p.value}
          </Typography>
        </Box>
      )
    },
    {
      field: "nom",
      headerName: "NOM DE L'ÉTABLISSEMENT",
      flex: 1.5,
      renderCell: (p) => (
        <Typography variant="body2" fontWeight={800} sx={{ letterSpacing: "0.5px" }}>
          {p.value.toUpperCase()}
        </Typography>
      )
    },
    {
      field: "adresse",
      headerName: "LOCALISATION / VILLE",
      flex: 1.5,
      renderCell: (p) => (
        <Stack direction="row" spacing={1} alignItems="center">
          <LocationOnOutlined sx={{ fontSize: 18, color: DRC_RED }} />
          <Typography variant="caption" fontWeight={600}>{p.value}</Typography>
        </Stack>
      )
    },
    {
      field: "capacite",
      headerName: "CAPACITÉ",
      width: 130,
      renderCell: (p) => (
        <Chip
          label={`${p.value} places`}
          size="small"
          icon={<NumbersOutlined style={{ color: inv }} />}
          sx={{ fontWeight: 900, borderRadius: 1, bgcolor: bc, color: inv, fontFamily: 'monospace' }}
        />
      )
    },
    {
      field: "actions",
      headerName: "ACTIONS",
      width: 120,
      sortable: false,
      renderCell: (p) => (
        <Stack direction="row" spacing={1}>
          <IconButton size="small" onClick={() => handleOpenModal(p.row)} sx={{ color: DRC_BLUE, bgcolor: alpha(DRC_BLUE, 0.1) }}>
            <EditOutlined fontSize="small" />
          </IconButton>
          <IconButton size="small" onClick={() => handleDelete(p.row.id)} sx={{ color: DRC_RED, bgcolor: alpha(DRC_RED, 0.1) }}>
            <DeleteSweepOutlined fontSize="small" />
          </IconButton>
        </Stack>
      )
    },
  ];

  if (loading && prisons.length === 0) return (
    <Box display="flex" flexDirection="column" justifyContent="center" alignItems="center" height="100vh" gap={2}>
      <Avatar src={sceauRdc} sx={{ width: 80, height: 80, animation: "pulse 2s infinite" }} />
      <CircularProgress sx={{ color: DRC_BLUE }} />
      <Typography variant="caption" fontWeight={800} fontFamily="monospace">CHARGEMENT SÉCURISÉ...</Typography>
    </Box>
  );

  return (
    <Box sx={{ p: { xs: 2, md: 4 }, bgcolor: theme.palette.background.default, minHeight: "100vh" }}>
      
      {/* HEADER STYLE INSTITUTIONNEL HIGH-TECH */}
      <Box sx={{ display: 'flex', height: 4, mb: 1, borderRadius: 1, overflow: 'hidden' }}>
        <Box sx={{ flex: 1, bgcolor: DRC_BLUE }} />
        <Box sx={{ flex: 1, bgcolor: DRC_YELLOW }} />
        <Box sx={{ flex: 1, bgcolor: DRC_RED }} />
      </Box>

      <Box
        display="flex"
        justifyContent="space-between"
        alignItems="center"
        mb={4}
        sx={{
          borderBottom: `2px solid ${alpha(bc, 0.1)}`,
          pb: 3,
          pt: 1
        }}
      >
        <Box display="flex" alignItems="center" gap={3}>
          {/* Sceau de la République (Rond avec Glow) */}
          <Box sx={{ position: 'relative' }}>
            <Avatar
              src={sceauRdc}
              alt="Sceau RDC"
              sx={{
                width: 75,
                height: 75,
                boxShadow: `0 0 20px ${alpha(DRC_YELLOW, 0.4)}`,
                bgcolor: "#fff",
                p: 0.5,
                border: `2px solid ${DRC_YELLOW}`
              }}
            />
          </Box>

          <Box>
            <Box display="flex" alignItems="center" gap={1} mb={0.5}>
              <ShieldOutlined sx={{ color: DRC_BLUE, fontSize: 20 }} />
              <Typography variant="caption" fontWeight={900} sx={{ letterSpacing: "2px", color: DRC_BLUE }}>
                RÉPUBLIQUE DÉMOCRATIQUE DU CONGO
              </Typography>
            </Box>
            <Typography variant="h4" fontWeight={900} sx={{ letterSpacing: "-1px", textTransform: "uppercase" }}>
              CARTOGRAPHIE PÉNITENTIAIRE
            </Typography>
            <Typography variant="body2" fontWeight={800} sx={{ opacity: 0.7 }}>
              MINISTÈRE DE LA JUSTICE • DIRECTION DES SERVICES PÉNITENTIAIRES
            </Typography>
          </Box>
        </Box>

        <Box display="flex" flexDirection="column" alignItems="flex-end" gap={1}>
          {/* Drapeau RDC */}
          <Box
            component="img"
            src={drapeauRdc}
            alt="Drapeau RDC"
            sx={{ width: 60, borderRadius: 1, boxShadow: 2 }}
          />
          <IconButton
            onClick={fetchPrisons}
            sx={{
              border: `1px solid ${alpha(bc, 0.2)}`,
              borderRadius: 1,
              "&:hover": { bgcolor: alpha(DRC_BLUE, 0.1), color: DRC_BLUE }
            }}
          >
            <Refresh />
          </IconButton>
        </Box>
      </Box>

      {/* TABLEAU DES DONNÉES HIGH-TECH */}
      <Paper elevation={4} sx={{ border: `1px solid ${alpha(bc, 0.1)}`, borderRadius: 2, overflow: 'hidden', backdropFilter: "blur(10px)", bgcolor: alpha(theme.palette.background.paper, 0.9) }}>
        <Box sx={{ height: 700, width: '100%' }}>
          <DataGrid
            rows={prisons}
            columns={columns}
            localeText={frFR.components.MuiDataGrid.defaultProps.localeText}
            slots={{ toolbar: CustomToolbar }}
            sx={{
                "& .MuiDataGrid-columnHeaders": { bgcolor: alpha(bc, 0.02), fontWeight: 900, textTransform: "uppercase" },
                "& .MuiDataGrid-cell": { borderBottom: `1px solid ${alpha(bc, 0.05)}` },
                "& .MuiDataGrid-row:hover": { bgcolor: alpha(DRC_BLUE, 0.04) },
                border: "none"
            }}
          />
        </Box>
      </Paper>

      {/* MODAL GESTION (AJOUT/MODIF) */}
      <Dialog
        open={openModal}
        onClose={() => setOpenModal(false)}
        fullWidth
        maxWidth="md"
        PaperProps={{
          sx: {
            borderRadius: 2,
            borderTop: `6px solid ${DRC_BLUE}`,
            backgroundImage: `linear-gradient(to bottom, ${alpha(DRC_BLUE, 0.02)}, transparent)`
          }
        }}
      >
        <DialogTitle sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pb: 1 }}>
          <Box display="flex" alignItems="center" gap={1.5}>
            <CorporateFareOutlined sx={{ color: DRC_BLUE, fontSize: 30 }} />
            <Box>
              <Typography variant="h6" fontWeight={900}>
                {currentPrison ? "MISE À JOUR DE L'ÉTABLISSEMENT" : "INSCRIPTION AU REGISTRE"}
              </Typography>
              <Typography variant="caption" fontFamily="monospace" color="textSecondary">
                PORTAIL D'ADMINISTRATION PÉNITENTIAIRE
              </Typography>
            </Box>
          </Box>
          <IconButton onClick={() => setOpenModal(false)} sx={{ color: bc }}><CloseOutlined /></IconButton>
        </DialogTitle>
        
        <DialogContent sx={{ p: 4 }}>
          <Grid container spacing={3} sx={{ mt: 0 }}>
            <Grid item xs={12} md={8}>
              <TextField
                fullWidth label="NOM DE L'ÉTABLISSEMENT PÉNITENTIAIRE" variant="outlined"
                value={formData.nom} onChange={(e) => setFormData({...formData, nom: e.target.value})}
                InputProps={{ startAdornment: <CorporateFareOutlined sx={{mr: 1, color: DRC_BLUE}} /> }}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth label="CODE IDENTIFIANT" variant="outlined"
                value={formData.code} onChange={(e) => setFormData({...formData, code: e.target.value})}
                placeholder="Ex: KIN-MAK"
                InputProps={{ sx: { fontFamily: 'monospace', fontWeight: 'bold', color: DRC_BLUE } }}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth label="ADRESSE COMPLETE / PROVINCE" variant="outlined"
                value={formData.adresse} onChange={(e) => setFormData({...formData, adresse: e.target.value})}
                InputProps={{ startAdornment: <LocationOnOutlined sx={{mr: 1, color: DRC_RED}} /> }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth label="CAPACITÉ D'ACCUEIL (PLACES)" type="number" variant="outlined"
                value={formData.capacite} onChange={(e) => setFormData({...formData, capacite: e.target.value})}
                InputProps={{ startAdornment: <NumbersOutlined sx={{mr: 1, color: DRC_YELLOW}} /> }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth label="ID VILLE DE RATTACHEMENT" type="number" variant="outlined"
                value={formData.ville} onChange={(e) => setFormData({...formData, ville: e.target.value})}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth label="DIRECTEUR EN CHARGE" variant="outlined"
                value={formData.directeur} onChange={(e) => setFormData({...formData, directeur: e.target.value})}
                InputProps={{ startAdornment: <SupervisorAccountOutlined sx={{mr: 1, color: bc}} /> }}
              />
            </Grid>
            
            <Grid item xs={12} sx={{ mt: 2 }}>
                <Button
                  fullWidth variant="contained" size="large"
                  onClick={handleSave}
                  startIcon={<SaveOutlined />}
                  sx={{
                    bgcolor: DRC_BLUE, color: "#fff", py: 2,
                    fontWeight: 900, borderRadius: 1, letterSpacing: "1px",
                    boxShadow: `0 4px 14px 0 ${alpha(DRC_BLUE, 0.39)}`,
                    "&:hover": { bgcolor: "#005bb7" }
                  }}
                >
                    VALIDER ET SYNCHRONISER LA BASE
                </Button>
            </Grid>
          </Grid>
        </DialogContent>
      </Dialog>

      {/* TOAST NOTIFICATION */}
      <Snackbar
        open={toast.open}
        autoHideDuration={4000}
        onClose={() => setToast({...toast, open: false})}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity={toast.severity}
          variant="filled"
          sx={{ fontWeight: 900, borderRadius: 2, boxShadow: 3, alignItems: 'center' }}
        >
          {toast.message}
        </Alert>
      </Snackbar>

    </Box>
  );
};

export default PrisonManager;