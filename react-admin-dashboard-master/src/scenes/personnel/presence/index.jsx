import React, { useState, useEffect, useRef } from "react";
import {
  Box, Typography, useTheme, alpha, Button, Grid, TextField, Alert,
  Avatar, Chip, Stack, LinearProgress, Paper, IconButton,
  Dialog, DialogContent, CircularProgress
} from "@mui/material";
import { DataGrid, frFR } from "@mui/x-data-grid";
import {
  FingerprintOutlined,
  CheckCircleOutline,
  AccessTimeOutlined,
  WarningAmberOutlined,
  FileDownloadOutlined,
  PersonOffOutlined,
  HistoryToggleOffOutlined,
  ShieldOutlined,
  EventNoteOutlined
} from "@mui/icons-material";
import { motion, AnimatePresence } from "framer-motion";

// --- IMAGES ---
import sceauRdc from "../../../assets/gouvernement rdc.png"; 
import drapeauRdc from "../../../assets/rdc.png";
import api from "../../../api"; // Import de l'instance axios préconfigurée

// --- COULEURS NATIONALES RDC ---
const RDC_BLUE = "#007FFF";
const RDC_YELLOW = "#F7D618";
const RDC_RED = "#CE1126";

/* ---------------- COMPOSANT STAT CARD ---------------- */
const StatBox = ({ title, value, icon, color }) => {
  const theme = useTheme();
  return (
    <Paper sx={{
      p: 2.5, borderRadius: "16px", flex: 1,
      borderLeft: `6px solid ${color}`,
      background: theme.palette.background.paper,
      boxShadow: theme.palette.mode === "dark" ? "0 10px 20px rgba(0,0,0,0.2)" : "0 10px 20px rgba(0,0,0,0.05)"
    }}>
      <Box display="flex" justifyContent="space-between" alignItems="center">
        <Box>
          <Typography variant="caption" sx={{ color: "text.secondary", fontWeight: 800, textTransform: "uppercase" }}>
            {title}
          </Typography>
          <Typography variant="h3" sx={{ fontWeight: 900, mt: 0.5, color: "text.primary" }}>{value}</Typography>
        </Box>
        <Box sx={{ p: 1.5, borderRadius: "12px", bgcolor: alpha(color, 0.1), color: color }}>
          {icon}
        </Box>
      </Box>
    </Paper>
  );
};

const PresencePersonnel = () => {
  const theme = useTheme();
  const [currentTime, setCurrentTime] = useState(new Date());
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [openScan, setOpenScan] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [matricule, setMatricule] = useState("");
  const [scanImage, setScanImage] = useState(null);
  const [scanPreview, setScanPreview] = useState("");
  const [cameraError, setCameraError] = useState("");
  const [cameraRetry, setCameraRetry] = useState(0);
  const [scanError, setScanError] = useState("");
  const [scanMessage, setScanMessage] = useState("");
  const [loadError, setLoadError] = useState("");
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [stats, setStats] = useState({ presents: 0, retards: 0, absents: 0, taux: "0%" });
  const [alerteCritique, setAlerteCritique] = useState(false);

  // Mise à jour de l'heure et date chaque seconde
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      setLoadError("");
      const [resPointages, resStats] = await Promise.all([
        api.get("/pointages/"),
        api.get("/pointages/statistiques_du_jour/")
      ]);
      
      const pointages = Array.isArray(resPointages.data) ? resPointages.data : resPointages.data?.results || [];
      const formattedRows = pointages.map(p => ({
        id: p.id,
        nom: [p.nom_agent, p.postnom_agent, p.prenom_agent].filter(Boolean).join(" "),
        matricule: p.matricule_agent,
        arrivee: p.heure_arrivee ? p.heure_arrivee.substring(0, 5) : "--:--",
        statut: p.statut,
        methode: p.methode
      }));

      setRows(formattedRows);
      const total = resStats.data.presents + resStats.data.retards + resStats.data.absents;
      const tauxCalculé = total > 0 ? Math.round(((resStats.data.presents + resStats.data.retards) / total) * 100) : 0;
      setStats({ ...resStats.data, taux: `${tauxCalculé}%` });
      setAlerteCritique((resStats.data.presents + resStats.data.retards) < 5);
    } catch (error) {
      console.error("Erreur", error);
      setLoadError("Le journal de présence n’a pas pu être chargé.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  useEffect(() => {
    if (!scanImage) {
      setScanPreview("");
      return undefined;
    }
    const previewUrl = URL.createObjectURL(scanImage);
    setScanPreview(previewUrl);
    return () => URL.revokeObjectURL(previewUrl);
  }, [scanImage]);

  useEffect(() => {
    if (!openScan) return undefined;
    let active = true;
    const openCamera = async () => {
      setCameraError("");
      setScanImage(null);
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError("La caméra nécessite un navigateur compatible et une origine HTTPS ou localhost.");
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
        if (!active) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) videoRef.current.srcObject = stream;
      } catch (error) {
        const message = error?.name === "NotAllowedError"
          ? "Autorisez l’accès à la caméra dans les paramètres du navigateur, puis réessayez."
          : error?.name === "NotFoundError"
            ? "Aucune caméra n’est disponible sur cet appareil."
            : "La caméra est indisponible. Vérifiez qu’elle n’est pas utilisée par une autre application.";
        setCameraError(message);
      }
    };
    openCamera();
    return () => {
      active = false;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    };
  }, [openScan, cameraRetry]);

  const captureScanImage = () => {
    const video = videoRef.current;
    if (!video || video.readyState < 2 || !video.videoWidth || !video.videoHeight) {
      setScanError("La vidéo n’est pas prête. Vérifiez la caméra puis réessayez.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    if (!context) {
      setScanError("Impossible de préparer la capture de la caméra.");
      return;
    }
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) {
        setScanError("La capture de l’image a échoué. Reprenez la photo.");
        return;
      }
      setScanImage(new File([blob], "pointage-facial.jpg", { type: "image/jpeg" }));
      setScanError("");
    }, "image/jpeg", 0.9);
  };

  const handleScan = async () => {
    if (!matricule.trim()) {
      setScanError("Saisissez le matricule de l’agent.");
      return;
    }
    if (!scanImage) {
      setScanError("Prenez d’abord une photo devant la caméra.");
      return;
    }
    setScanning(true);
    setScanError("");
    setScanMessage("");
    try {
      const payload = new FormData();
      payload.append("matricule", matricule.trim());
      payload.append("image", scanImage);
      const response = await api.post("/pointages/scanner/", payload, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setScanMessage(response.data?.message || `${response.data?.agent || "Agent"} : pointage accepté (${response.data?.statut || "enregistré"}).`);
      await fetchData();
      setOpenScan(false);
      setMatricule("");
      setScanImage(null);
    } catch (error) {
      setScanError(error.response?.data?.error || error.response?.data?.detail || "La vérification biométrique a échoué.");
    } finally {
      setScanning(false);
    }
  };

  const columns = [
    {
      field: "agent",
      headerName: "Agent Pénitentiaire",
      flex: 1.5,
      renderCell: (params) => (
        <Box display="flex" alignItems="center" gap={1.5}>
          <Avatar sx={{ width: 35, height: 35, bgcolor: RDC_BLUE, fontWeight: 800, border: `2px solid ${RDC_YELLOW}` }}>
            {params.row.nom[0]}
          </Avatar>
          <Box>
            <Typography variant="body2" fontWeight={800}>{params.row.nom}</Typography>
            <Typography variant="caption" sx={{ color: RDC_BLUE, fontWeight: 700 }}>{params.row.matricule}</Typography>
          </Box>
        </Box>
      )
    },
    { 
      field: "arrivee", 
      headerName: "Heure Arrivée", 
      width: 130,
      renderCell: (params) => <Typography variant="body2" fontWeight={700} color="text.primary">{params.value}</Typography>
    },
    {
      field: "statut",
      headerName: "Statut",
      width: 150,
      renderCell: ({ value }) => {
        const color = value === "PRÉSENT" ? "#2e7d32" : value === "RETARD" ? RDC_RED : "#757575";
        return (
          <Chip 
            label={value} 
            size="small" 
            sx={{ fontWeight: 900, bgcolor: alpha(color, 0.1), color: color, borderRadius: "4px" }} 
          />
        );
      }
    },
    {
      field: "methode",
      headerName: "Authentification",
      flex: 1,
      renderCell: (params) => (
        <Stack direction="row" spacing={1} alignItems="center">
          <FingerprintOutlined sx={{ fontSize: 18, color: RDC_BLUE }} />
          <Typography variant="caption" fontWeight={700}>{params.value}</Typography>
        </Stack>
      )
    },
  ];

  return (
    <Box sx={{ p: { xs: 2, md: 4 }, bgcolor: "background.default", minHeight: "100vh" }}>
      
      {/* HEADER OFFICIEL AVEC DATE ET LOGOS */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={4}>
        <Stack direction="row" spacing={3} alignItems="center">
          <Box component="img" src={sceauRdc} sx={{ height: 80, filter: "drop-shadow(0 2px 4px rgba(0,0,0,0.1))" }} />
          <Box>
            <Typography variant="h6" fontWeight={900} sx={{ letterSpacing: 1, color: RDC_BLUE, lineHeight: 1.2 }}>
              RÉPUBLIQUE DÉMOCRATIQUE DU CONGO
            </Typography>
            <Typography variant="body2" sx={{ fontWeight: 700, color: "text.secondary" }}>
              Ministère de la Justice • Service de Biométrie
            </Typography>
            <Box sx={{ display: 'flex', mt: 0.5, height: 3, width: 100 }}>
                <Box sx={{ flex: 4, bgcolor: RDC_BLUE }} />
                <Box sx={{ flex: 1, bgcolor: RDC_YELLOW }} />
                <Box sx={{ flex: 1, bgcolor: RDC_RED }} />
            </Box>
          </Box>
        </Stack>

        <Stack direction="row" spacing={4} alignItems="center">
          <Box sx={{ textAlign: 'right' }}>
            <Stack direction="row" spacing={1} alignItems="center" justifyContent="flex-end">
              <AccessTimeOutlined sx={{ color: RDC_BLUE, fontSize: 28 }} />
              <Typography variant="h4" fontWeight={900} sx={{ color: "text.primary" }}>
                {currentTime.toLocaleTimeString("fr-FR", { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
              </Typography>
            </Stack>
            <Stack direction="row" spacing={1} alignItems="center" justifyContent="flex-end">
              <EventNoteOutlined sx={{ color: RDC_RED, fontSize: 18 }} />
              <Typography variant="body1" fontWeight={700} sx={{ color: "text.secondary", textTransform: 'capitalize' }}>
                {currentTime.toLocaleDateString("fr-FR", { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
              </Typography>
            </Stack>
          </Box>
          <Box component="img" src={drapeauRdc} sx={{ height: 45, borderRadius: "4px", boxShadow: "0 2px 8px rgba(0,0,0,0.2)" }} />
        </Stack>
      </Box>

      {/* KPI SECTION */}
      <Stack direction={{ xs: "column", md: "row" }} spacing={3} mb={4}>
        <StatBox title="Présents" value={stats.presents} icon={<CheckCircleOutline />} color="#2e7d32" />
        <StatBox title="Retards" value={stats.retards} icon={<AccessTimeOutlined />} color={RDC_YELLOW} />
        <StatBox title="Absents" value={stats.absents} icon={<PersonOffOutlined />} color={RDC_RED} />
        <StatBox title="Taux de présence" value={stats.taux} icon={<HistoryToggleOffOutlined />} color={RDC_BLUE} />
      </Stack>

      {loadError && <Alert severity="error" sx={{ mb: 2 }}>{loadError}</Alert>}
      {scanMessage && <Alert severity="success" sx={{ mb: 2 }}>{scanMessage}</Alert>}
      <Grid container spacing={3}>
        <Grid item xs={12} lg={8}>
          <Paper sx={{ borderRadius: "16px", overflow: "hidden", border: "1px solid", borderColor: "divider" }}>
            <Box p={2} bgcolor="background.paper" borderBottom="1px solid" borderColor="divider" display="flex" justifyContent="space-between" alignItems="center">
               <Typography variant="body1" fontWeight={800}>Journal de l'Unité Biométrique</Typography>
               <Button onClick={() => setOpenScan(true)} size="small" variant="contained" sx={{ bgcolor: RDC_BLUE, fontWeight: 800 }}>
                 Nouveau Pointage
               </Button>
            </Box>
            <Box sx={{ height: 500 }}>
              <DataGrid
                rows={rows}
                columns={columns}
                loading={loading}
                localeText={frFR.components.MuiDataGrid.defaultProps.localeText}
                sx={{ border: "none", bgcolor: "background.paper", color: "text.primary", "& .MuiDataGrid-columnHeader": { bgcolor: theme.palette.mode === "dark" ? "#22344A" : "#f8f9fa" } }}
              />
            </Box>
          </Paper>
        </Grid>

        <Grid item xs={12} lg={4}>
          <Paper sx={{ p: 3, borderRadius: "16px", height: "100%", bgcolor: "background.paper" }}>
            <Typography variant="h6" fontWeight={800} mb={3}>Analyse de Sécurité</Typography>
            
            <Stack spacing={4}>
                <Box>
                    <Box display="flex" justifyContent="space-between" mb={1}>
                        <Typography variant="caption" fontWeight={800}>QUOTA SÉCURITÉ NORD</Typography>
                        <Typography variant="caption" fontWeight={800} color={alerteCritique ? RDC_RED : "success.main"}>
                            {stats.presents} AGENTS ACTIFS
                        </Typography>
                    </Box>
                    <LinearProgress variant="determinate" value={Math.min(stats.presents * 20, 100)} sx={{ height: 10, borderRadius: 5, bgcolor: theme.palette.action.hover, "& .MuiLinearProgress-bar": { bgcolor: alerteCritique ? RDC_RED : RDC_BLUE } }} />
                </Box>

                <AnimatePresence>
                  {alerteCritique ? (
                    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                      <Box sx={{ 
                        p: 2.5, bgcolor: alpha(RDC_RED, 0.05), border: `2px dashed ${RDC_RED}`, borderRadius: "12px",
                        animation: "blink-red 2s infinite"
                      }}>
                        <Stack direction="row" spacing={1} mb={1}>
                          <WarningAmberOutlined sx={{ color: RDC_RED }} />
                          <Typography variant="subtitle2" fontWeight={900} color={RDC_RED}>ALERTE EFFECTIF CRITIQUE</Typography>
                        </Stack>
                        <Typography variant="body2" fontSize="0.8rem" fontWeight={600} color={RDC_RED}>
                          Le système a détecté un manque d'officiers. 
                          <strong> Les transferts de détenus doivent être suspendus.</strong>
                        </Typography>
                      </Box>
                    </motion.div>
                  ) : (
                    <Box sx={{ p: 2.5, bgcolor: alpha("#2e7d32", 0.05), border: `1px solid #2e7d32`, borderRadius: "12px" }}>
                       <Stack direction="row" spacing={1} mb={1}>
                          <CheckCircleOutline sx={{ color: "#2e7d32" }} />
                          <Typography variant="subtitle2" fontWeight={900} color="#2e7d32">SÉCURITÉ OPÉRATIONNELLE</Typography>
                        </Stack>
                        <Typography variant="body2" fontSize="0.8rem">Effectif suffisant pour les opérations.</Typography>
                    </Box>
                  )}
                </AnimatePresence>
            </Stack>
          </Paper>
        </Grid>
      </Grid>

      {/* MODAL SCAN */}
      <Dialog open={openScan} onClose={() => !scanning && setOpenScan(false)} maxWidth="xs" fullWidth>
        <DialogContent sx={{ textAlign: 'center', py: 6 }}>
          {scanning ? (
            <Stack alignItems="center" spacing={3}>
              <CircularProgress size={60} sx={{ color: RDC_BLUE }} />
              <Typography variant="h6" fontWeight={800}>VÉRIFICATION BIOMÉTRIQUE...</Typography>
            </Stack>
          ) : (
            <Stack alignItems="center" spacing={3}>
              <Avatar sx={{ width: 80, height: 80, bgcolor: alpha(RDC_BLUE, 0.1), color: RDC_BLUE }}>
                <FingerprintOutlined sx={{ fontSize: 45 }} />
              </Avatar>
              <Box>
                <Typography variant="h5" fontWeight={900}>POINTAGE BIOMÉTRIQUE</Typography>
                <Typography variant="body2" color="text.secondary">Saisissez le matricule puis capturez le visage pour vérification.</Typography>
              </Box>
              <TextField
                fullWidth
                label="Matricule de l’agent"
                value={matricule}
                onChange={(event) => setMatricule(event.target.value)}
                autoComplete="off"
              />
              {cameraError ? (
                <Stack spacing={1} sx={{ width: "100%" }}>
                  <Alert severity="warning">{cameraError}</Alert>
                  <Button variant="outlined" onClick={() => setCameraRetry((count) => count + 1)}>
                    Réessayer l’accès caméra
                  </Button>
                </Stack>
              ) : (
                <Box sx={{ width: "100%", bgcolor: "#000", borderRadius: 2, overflow: "hidden" }}>
                  {scanImage ? (
                    <Box component="img" src={scanPreview} alt="Capture biométrique" sx={{ width: "100%", display: "block" }} />
                  ) : (
                    <Box component="video" ref={videoRef} autoPlay playsInline sx={{ width: "100%", display: "block" }} />
                  )}
                </Box>
              )}
              {scanError && <Alert severity="error" sx={{ width: "100%" }}>{scanError}</Alert>}
              {!cameraError && !scanImage && <Button variant="outlined" fullWidth onClick={captureScanImage}>Capturer l’image</Button>}
              {scanImage && <Button variant="outlined" fullWidth onClick={() => setScanImage(null)}>Reprendre la photo</Button>}
              <Button
                variant="contained"
                fullWidth
                onClick={handleScan}
                disabled={scanning || Boolean(cameraError) || !scanImage}
                sx={{ bgcolor: RDC_BLUE, fontWeight: 800, py: 1.5 }}
              >
                Vérifier et enregistrer le pointage
              </Button>
            </Stack>
          )}
        </DialogContent>
      </Dialog>

      <style>
        {`
          @keyframes blink-red {
            0% { border-color: ${RDC_RED}; }
            50% { border-color: transparent; }
            100% { border-color: ${RDC_RED}; }
          }
        `}
      </style>
    </Box>
  );
};

export default PresencePersonnel;