import React, { useState, useRef, useCallback, useEffect } from "react";
import {
  Box, Typography, useTheme, Button, Grid, Stack, Paper, LinearProgress, alpha,
  Autocomplete, TextField, CircularProgress, Snackbar, Alert, Avatar
} from "@mui/material";
import Webcam from "react-webcam";
import {
  Fingerprint, Face, PhotoCamera, Refresh, Save, PanToolOutlined, CheckCircle,
  ShieldOutlined, Sensors, ErrorOutline, AppRegistration, Search
} from "@mui/icons-material";

// Imports API et Assets
import api from "../../../api";
import sceauRdc from "../../../assets/gouvernement rdc.png";
import drapeauRdc from "../../../assets/rdc.png";

// COULEURS OFFICIELLES RDC
const RDC_BLUE = "#007FFF";
const RDC_YELLOW = "#F7D618";
const RDC_RED = "#CE1021";

// Utilitaire : Convertir Base64 (Webcam) en Blob (Fichier pour Django)
const dataURItoBlob = (dataURI) => {
  const byteString = atob(dataURI.split(',')[1]);
  const mimeString = dataURI.split(',')[0].split(':')[1].split(';')[0];
  const ab = new ArrayBuffer(byteString.length);
  const ia = new Uint8Array(ab);
  for (let i = 0; i < byteString.length; i++) {
    ia[i] = byteString.charCodeAt(i);
  }
  return new Blob([ab], { type: mimeString });
};

const IdentificationBiometrique = () => {
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";
  const bc = isDark ? "#fff" : "#000";
  const webcamRef = useRef(null);

  // ÉTATS GESTION DÉTENUS & RECHERCHE
  const [detenus, setDetenus] = useState([]);
  const [selectedDetenu, setSelectedDetenu] = useState(null);
  const [loadingDetenus, setLoadingDetenus] = useState(false);

  // ÉTATS BIOMÉTRIE
  const [capturedFingers, setCapturedFingers] = useState({
    L1: null, L2: null, L3: null, L4: null, L5: null,
    R1: null, R2: null, R3: null, R4: null, R5: null
  });
  const [capturedFace, setCapturedFace] = useState(null);
  const [isCapturing, setIsCapturing] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // NOTIFICATIONS
  const [toast, setToast] = useState({ open: false, message: "", severity: "info" });

  // CHARGEMENT DES DÉTENUS
  const fetchDetenus = async () => {
    setLoadingDetenus(true);
    try {
      const response = await api.get("detenus/");
      setDetenus(response.data);
    } catch (error) {
      console.error("Erreur de chargement des détenus:", error);
      setToast({ open: true, message: "Erreur de connexion au serveur central.", severity: "error" });
    } finally {
      setLoadingDetenus(false);
    }
  };

  useEffect(() => {
    fetchDetenus();
  }, []);

  // 1. SIMULATION DE CAPTURE EMPREINTES (Conservée intacte)
  const simulateFingerCapture = (fingerId) => {
    if (capturedFingers[fingerId]) return;
    setIsCapturing(fingerId);
    
    setTimeout(() => {
      const mockTemplate = `ANSI_378_${fingerId}_${Math.random().toString(36).toUpperCase().substring(7)}`;
      setCapturedFingers(prev => ({ ...prev, [fingerId]: mockTemplate }));
      setIsCapturing(null);
    }, 1200);
  };

  // 2. CAPTURE FACE
  const captureFace = useCallback(() => {
    const imageSrc = webcamRef.current.getScreenshot();
    setCapturedFace(imageSrc);
  }, [webcamRef]);

  // 3. SOUMISSION AU BACKEND (DJANGO)
  const handleFinaliser = async () => {
    if (!selectedDetenu || !capturedFace) {
      setToast({ open: true, message: "Veuillez sélectionner un détenu et capturer le visage.", severity: "warning" });
      return;
    }

    setIsSubmitting(true);
    try {
      const formData = new FormData();
      formData.append("detenu", selectedDetenu.id);
      formData.append("camera", "Station Base Makala-01"); // Info optionnelle

      // Conversion image
      const imageBlob = dataURItoBlob(capturedFace);
      formData.append("image", imageBlob, `face_${selectedDetenu.matricule}.jpg`);

      // Envoi au serveur
      const response = await api.post("reconnaissance-faciale/enregistrer-visage/", formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });

      console.log("SYNC RÉUSSIE:", response.data);
      setToast({ open: true, message: "IDENTITÉ BIOMÉTRIQUE ENREGISTRÉE AVEC SUCCÈS", severity: "success" });

      // Réinitialiser après succès
      setTimeout(() => {
        setCapturedFace(null);
        setSelectedDetenu(null);
      }, 3000);

    } catch (error) {
      console.error("Erreur lors de l'enregistrement:", error);
      const errorMsg = error.response?.data?.error || "Échec du cryptage et de l'envoi au serveur.";
      setToast({ open: true, message: errorMsg, severity: "error" });
    } finally {
      setIsSubmitting(false);
    }
  };

  const fingerCount = Object.values(capturedFingers).filter(Boolean).length;
  const progress = (fingerCount * 10);

  // COMPOSANT DOIGT (Style Interface Tactile)
  const FingerIcon = ({ id, label }) => {
    const isDone = !!capturedFingers[id];
    const active = isCapturing === id;

    return (
      <Box 
        onClick={() => simulateFingerCapture(id)}
        sx={{ 
          cursor: 'pointer', textAlign: 'center', p: 1.5,
          border: `2px solid ${isDone ? RDC_BLUE : active ? RDC_YELLOW : alpha(bc, 0.2)}`,
          bgcolor: isDone ? alpha(RDC_BLUE, 0.05) : active ? alpha(RDC_YELLOW, 0.1) : "transparent",
          transition: "0.2s", position: 'relative',
          "&:hover": { bgcolor: alpha(bc, 0.05), borderColor: bc }
        }}
      >
        {active ? (
            <CircularProgressRDC size={24} />
        ) : (
            <Fingerprint sx={{ fontSize: 32, color: isDone ? RDC_BLUE : alpha(bc, 0.3) }} />
        )}
        <Typography variant="caption" display="block" fontWeight={900} sx={{ mt: 0.5 }}>{label}</Typography>
        {isDone && <CheckCircle sx={{ position: 'absolute', top: 2, right: 2, fontSize: 14, color: RDC_BLUE }} />}
      </Box>
    );
  };

  return (
    <Box m="20px">
      {/* HEADER INSTITUTIONNEL RDC */}
      <Box display="flex" justifyContent="space-between" alignItems="center" sx={{ borderBottom: `4px solid ${bc}`, pb: 2, mb: 3, position: "relative" }}>
        {/* Ligne Tricolore RDC */}
        <Box sx={{ position: "absolute", bottom: -4, left: 0, width: "100%", height: "4px", display: "flex" }}>
          <Box sx={{ flex: 1, bgcolor: RDC_BLUE }} />
          <Box sx={{ flex: 1, bgcolor: RDC_YELLOW }} />
          <Box sx={{ flex: 1, bgcolor: RDC_RED }} />
        </Box>

        <Box display="flex" alignItems="center" gap={3}>
          {/* Sceau de la République (Rond) */}
          <Avatar
            src={sceauRdc}
            alt="Sceau RDC"
            sx={{ width: 80, height: 80, boxShadow: 3, bgcolor: "#fff", p: 0.5, border: `2px solid ${RDC_YELLOW}` }}
          />
          <Box>
            <Box display="flex" alignItems="center" gap={1} mb={0.5}>
              <ShieldOutlined sx={{ color: RDC_BLUE }} />
              <Typography variant="caption" fontWeight={900} sx={{ letterSpacing: "2px", color: RDC_BLUE }}>
                RÉPUBLIQUE DÉMOCRATIQUE DU CONGO
              </Typography>
            </Box>
            <Typography variant="h4" fontWeight={900}>UNITÉ BIOMÉTRIQUE PÉNITENTIAIRE</Typography>
            <Typography variant="body2" sx={{ opacity: 0.7, fontWeight: 700 }}>MINISTÈRE DE LA JUSTICE | STATION KINSHASA N° 42-B</Typography>
          </Box>
        </Box>

        <Box textAlign="right" display="flex" flexDirection="column" alignItems="flex-end">
          <img src={drapeauRdc} alt="Drapeau RDC" style={{ width: "60px", marginBottom: "8px", borderRadius: "4px" }} />
          <Typography variant="h4" fontWeight={900} color={RDC_BLUE}>{progress}%</Typography>
          <Typography variant="caption" fontWeight={900}>CONFORMITÉ DOSSIER</Typography>
        </Box>
      </Box>

      {/* ZONE DE RECHERCHE DU DÉTENU */}
      <Paper sx={{ p: 2, mb: 3, border: `1px solid ${alpha(bc, 0.2)}`, bgcolor: alpha(RDC_BLUE, 0.02) }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} md={12}>
            <Autocomplete
              options={detenus}
              getOptionLabel={(option) => `${option.matricule} - ${option.nom} ${option.postnom} ${option.prenom}`}
              loading={loadingDetenus}
              value={selectedDetenu}
              onChange={(event, newValue) => setSelectedDetenu(newValue)}
              renderInput={(params) => (
                <TextField
                  {...params}
                  label="Recherche Avancée du Détenu (Matricule, Nom...)"
                  variant="outlined"
                  InputProps={{
                    ...params.InputProps,
                    startAdornment: <Search sx={{ color: alpha(bc, 0.5), mr: 1, ml: 1 }} />,
                    endAdornment: (
                      <React.Fragment>
                        {loadingDetenus ? <CircularProgress color="inherit" size={20} /> : null}
                        {params.InputProps.endAdornment}
                      </React.Fragment>
                    ),
                  }}
                />
              )}
              renderOption={(props, option) => (
                <li {...props}>
                  <Box display="flex" flexDirection="column">
                    <Typography variant="body1" fontWeight={700}>
                      {option.matricule} | {option.nom} {option.postnom}
                    </Typography>
                    <Typography variant="caption" color="textSecondary">
                      {option.statut_juridique} - {option.prison_nom || "Centre Pénitentiaire"}
                    </Typography>
                  </Box>
                </li>
              )}
            />
          </Grid>
        </Grid>
      </Paper>

      <Grid container spacing={3}>
        {/* SECTION GAUCHE : PORTRAIT */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 0, border: `2px solid ${bc}`, borderRadius: 0, boxShadow: "none", overflow: 'hidden', opacity: selectedDetenu ? 1 : 0.5, pointerEvents: selectedDetenu ? 'auto' : 'none' }}>
            <Box sx={{ bgcolor: bc, color: isDark ? "#000" : "#fff", p: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
              <Face fontSize="small" />
              <Typography variant="caption" fontWeight={900}>PORTRAIT JUDICIAIRE (FACE)</Typography>
            </Box>
            
            <Box sx={{ width: "100%", height: "350px", bgcolor: "#000", position: 'relative' }}>
              {!capturedFace ? (
                <Webcam
                  audio={false}
                  ref={webcamRef}
                  screenshotFormat="image/jpeg"
                  width="100%"
                  height="100%"
                  videoConstraints={{ facingMode: "user" }}
                  style={{ objectFit: "cover" }}
                />
              ) : (
                <Box component="img" src={capturedFace} sx={{ width: "100%", height: "100%", objectFit: "cover", filter: "grayscale(100%)" }} />
              )}
              {/* Overlay de visée */}
              <Box sx={{ position: 'absolute', top: '10%', left: '15%', width: '70%', height: '70%', border: `1px dashed ${alpha('#fff', 0.5)}`, pointerEvents: 'none' }}>
                {/* Repères pour les yeux */}
                <Box sx={{ position: 'absolute', top: '35%', left: '20%', width: '10px', height: '2px', bgcolor: 'rgba(0,255,0,0.5)' }} />
                <Box sx={{ position: 'absolute', top: '35%', right: '20%', width: '10px', height: '2px', bgcolor: 'rgba(0,255,0,0.5)' }} />
              </Box>
            </Box>

            <Stack direction="row" spacing={0} sx={{ borderTop: `2px solid ${bc}` }}>
              <Button 
                fullWidth 
                variant="contained" 
                sx={{ bgcolor: RDC_RED, color: "#fff", borderRadius: 0, fontWeight: 900, py: 2, "&:hover": { bgcolor: "#A10D1A" } }}
                startIcon={<PhotoCamera />}
                onClick={captureFace}
                disabled={!!capturedFace}
              >
                CAPTURER LE CLICHÉ
              </Button>
              {capturedFace && (
                <Button sx={{ bgcolor: bc, color: isDark ? "#000" : "#fff", borderRadius: 0, px: 3 }} onClick={() => setCapturedFace(null)}>
                  <Refresh />
                </Button>
              )}
            </Stack>
          </Paper>
        </Grid>

        {/* SECTION DROITE : EMPREINTES */}
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3, border: `2px solid ${bc}`, borderRadius: 0, boxShadow: "none", bgcolor: alpha(bc, 0.02), opacity: selectedDetenu ? 1 : 0.5 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
              <Typography variant="h5" fontWeight={900} sx={{ textTransform: "uppercase", display: 'flex', alignItems: 'center', gap: 1 }}>
                <PanToolOutlined /> Relevé Décaphilaire
              </Typography>
              <Sensors sx={{ color: RDC_BLUE }} />
            </Box>
            
            <LinearProgress 
              variant="determinate" 
              value={progress} 
              sx={{ height: 12, mb: 4, borderRadius: 0, bgcolor: alpha(bc, 0.1), "& .MuiLinearProgress-bar": { bgcolor: RDC_BLUE } }} 
            />

            <Grid container spacing={4}>
              <Grid item xs={12} sm={6}>
                <Typography variant="caption" mb={2} display="block" fontWeight={900} sx={{ borderLeft: `4px solid ${RDC_BLUE}`, pl: 1 }}>MAIN GAUCHE</Typography>
                <Box display="grid" gridTemplateColumns="repeat(5, 1fr)" gap={1}>
                  {['L5','L4','L3','L2','L1'].map(f => <FingerIcon key={f} id={f} label={f} />)}
                </Box>
              </Grid>
              <Grid item xs={12} sm={6}>
                <Typography variant="caption" mb={2} display="block" fontWeight={900} sx={{ borderLeft: `4px solid ${RDC_BLUE}`, pl: 1 }}>MAIN DROITE</Typography>
                <Box display="grid" gridTemplateColumns="repeat(5, 1fr)" gap={1}>
                  {['R1','R2','R3','R4','R5'].map(f => <FingerIcon key={f} id={f} label={f} />)}
                </Box>
              </Grid>
            </Grid>

            <Box mt={4} p={2} sx={{ border: `1px dashed ${alpha(bc, 0.3)}`, bgcolor: alpha(bc, 0.05) }}>
              <Stack direction="row" spacing={2} alignItems="center">
                <ErrorOutline fontSize="small" sx={{ color: RDC_BLUE }} />
                <Typography variant="caption" fontWeight={700}>
                  PROTOCOLE : Assurez-vous que le capteur est propre. Le visage doit être bien éclairé de face. Les données sont soumises à la loi sur la protection des données de la RDC.
                </Typography>
              </Stack>
            </Box>
          </Paper>
        </Grid>

        {/* ACTIONS FINALES */}
        <Grid item xs={12}>
          <Button 
            fullWidth
            size="large"
            variant="contained" 
            disabled={!selectedDetenu || !capturedFace || isSubmitting}
            sx={{ 
              bgcolor: bc, 
              color: isDark ? "#000" : "#fff",
              py: 2.5, 
              borderRadius: 0,
              fontWeight: 900,
              fontSize: "1.2rem",
              boxShadow: "none",
              "&:hover": { bgcolor: alpha(bc, 0.8) },
              "&.Mui-disabled": { bgcolor: alpha(bc, 0.1), color: alpha(bc, 0.3) }
            }}
            startIcon={isSubmitting ? <CircularProgress size={24} color="inherit" /> : <AppRegistration fontSize="large" />}
            onClick={handleFinaliser}
          >
            {isSubmitting ? "CRYPTAGE ET ENVOI AU SERVEUR..." : "VALIDER ET SYNCHRONISER L'IDENTITÉ"}
          </Button>
        </Grid>
      </Grid>

      {/* TOAST DE NOTIFICATION */}
      <Snackbar open={toast.open} autoHideDuration={6000} onClose={() => setToast({ ...toast, open: false })} anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}>
        <Alert onClose={() => setToast({ ...toast, open: false })} severity={toast.severity} sx={{ width: '100%', fontWeight: 'bold' }}>
          {toast.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

// Loader Style RDC (Empreintes)
const CircularProgressRDC = ({ size }) => (
    <Box sx={{ display: 'inline-block', width: size, height: size, border: '3px solid rgba(0,0,0,0.1)', borderTopColor: RDC_BLUE, borderRadius: '50%', animation: 'spin 1s linear infinite', mb: 1 }}>
        <style>{`@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }`}</style>
    </Box>
);

export default IdentificationBiometrique;