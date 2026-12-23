import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
// 🚀 TON INSTANCE PERSONNALISÉE
import api from "../../../api"; 
import {
  Box, Typography, useTheme, alpha, Button, Grid, Paper,
  TextField, MenuItem, Stack, Snackbar, Alert, Autocomplete,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Dialog, DialogTitle, DialogContent, DialogActions, Chip, Divider, Avatar
} from "@mui/material";
import {
  BalanceOutlined, DescriptionOutlined, UploadFileOutlined,
  SaveOutlined, ArrowBackOutlined, GavelOutlined, SearchOutlined,
  CalendarMonthOutlined, HourglassEmptyOutlined, SecurityOutlined
} from "@mui/icons-material";

// ASSETS IMPORTS
import sceauRdc from "../../../assets/gouvernement rdc.png";
import drapeauRdc from "../../../assets/rdc.png";

// COULEURS OFFICIELLES RDC
const RDC_BLUE = "#007FFF";
const RDC_YELLOW = "#F7D618";
const RDC_RED = "#CE1021";

const TYPE_DOC_CHOICES = [
  { value: "MAP", label: "Mandat d'Arrêt Provisoire" },
  { value: "ODP", label: "Ordonnance de Détention Préventive" },
  { value: "JUGEMENT", label: "Jugement de Condamnation" },
  { value: "ARRET", label: "Arrêt de Justice/Appel" },
  { value: "LRP", label: "Levée de l'Écrou" },
];

const GestionJudiciaire = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const { detenuId } = useParams();
  
  const isDark = theme.palette.mode === "dark";
  const bc = isDark ? "#fff" : "#000";

  // --- ÉTATS ---
  const [listeDetenus, setListeDetenus] = useState([]);
  const [parquets, setParquets] = useState([]);
  const [tribunaux, setTribunaux] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [nomDetenu, setNomDetenu] = useState("");
  const [snackbar, setSnackbar] = useState({ open: false, msg: "", type: "success" });

  // État du Dossier Judiciaire (Mis à jour avec les inputs de l'algorithme)
  const [dossier, setDossier] = useState({
    numero_rmp: "", numero_rp: "", parquet_origine: "",
    tribunal_saisi: "", magistrat_instructeur: "",
    chef_inculpation: "", peine_prononcee: "",
    date_faits: "", date_jugement: "",
    // Nouveaux champs pour l'algo backend
    date_debut_detention: "",
    peine_ans: 0, peine_mois: 0, peine_jours: 0,
    date_expiration_peine: ""
  });

  // État du Modal d'Ajout de Document
  const [openDocModal, setOpenDocModal] = useState(false);
  const [newDoc, setNewDoc] = useState({
    type_document: "MAP", numero_document: "", parquet_emetteur: "",
    date_emission: "", date_expiration: "", fichier_scanne: null
  });

  // --- CHARGEMENT INITIAL ---
  useEffect(() => {
    const fetchInitial = async () => {
      try {
        const [resParquets, resTribunaux, resListe] = await Promise.all([
          api.get("parquets/"),
          api.get("tribunaux/"),
          api.get("detenus/")
        ]);
        
        setParquets(resParquets.data);
        setTribunaux(resTribunaux.data);
        setListeDetenus(resListe.data);

        if (detenuId && detenuId !== "undefined") {
          chargerDetailsDetenu(detenuId);
        }
      } catch (err) {
        console.error("Erreur d'initialisation", err);
        showMessage("Erreur de connexion au serveur", "error");
      }
    };
    fetchInitial();
  }, [detenuId]);

  // Fonction pour charger le dossier d'un détenu spécifique
  const chargerDetailsDetenu = async (id) => {
    try {
      const resDetenu = await api.get(`detenus/${id}/`);
      setNomDetenu(`${resDetenu.data.nom} ${resDetenu.data.postnom} ${resDetenu.data.prenom || ""}`);
      
      if (resDetenu.data.dossier_judiciaire) {
        setDossier(resDetenu.data.dossier_judiciaire);
      } else {
        setDossier({
          numero_rmp: "", numero_rp: "", parquet_origine: "", tribunal_saisi: "", magistrat_instructeur: "",
          chef_inculpation: "", peine_prononcee: "", date_faits: "", date_jugement: "",
          date_debut_detention: "", peine_ans: 0, peine_mois: 0, peine_jours: 0, date_expiration_peine: ""
        });
      }
      
      const resDocs = await api.get(`documents-ecrou/?detenu=${id}`);
      setDocuments(resDocs.data);

    } catch (err) {
      console.error(err);
      showMessage("Erreur lors du chargement du dossier", "error");
    }
  };

  // --- HANDLERS DOSSIER ---
  const handleDossierChange = (e) => {
    const { name, value } = e.target;
    // Conversion numérique pour les champs de l'algorithme
    const finalValue = ["peine_ans", "peine_mois", "peine_jours"].includes(name)
      ? (parseInt(value, 10) || 0)
      : value;

    let updatedDossier = { ...dossier, [name]: finalValue };

    // Auto-remplissage du tribunal si on choisit un parquet
    if (name === "parquet_origine" && value) {
      const selectedParquet = parquets.find(p => p.id === value);
      if (selectedParquet && selectedParquet.tribunal) {
        updatedDossier.tribunal_saisi = selectedParquet.tribunal;
      }
    }

    setDossier(updatedDossier);
  };

  const sauvegarderDossier = async () => {
    try {
      let res;
      if (dossier.id) {
        res = await api.put(`dossiers-judiciaires/${dossier.id}/`, { ...dossier, detenu: detenuId });
      } else {
        res = await api.post(`dossiers-judiciaires/`, { ...dossier, detenu: detenuId });
      }
      // On recharge l'état pour obtenir la date_expiration_peine fraîchement calculée par le backend
      if (res.data) {
        setDossier(res.data);
      }
      showMessage("Dossier et calcul du quantum mis à jour.", "success");
    } catch (err) {
      console.error(err);
      showMessage("Erreur lors de la sauvegarde du dossier.", "error");
    }
  };

  // --- HANDLERS DOCUMENTS ---
  const handleDocChange = (e) => {
    setNewDoc({ ...newDoc, [e.target.name]: e.target.value });
  };

  const handleFileChange = (e) => {
    setNewDoc({ ...newDoc, fichier_scanne: e.target.files[0] });
  };

  const ajouterDocument = async () => {
    if (!newDoc.fichier_scanne) {
      showMessage("Veuillez joindre le fichier scanné (PDF/Image).", "error");
      return;
    }

    const formData = new FormData();
    formData.append("detenu", detenuId);
    formData.append("type_document", newDoc.type_document);
    formData.append("numero_document", newDoc.numero_document);
    formData.append("parquet_emetteur", newDoc.parquet_emetteur);
    formData.append("date_emission", newDoc.date_emission);
    if (newDoc.date_expiration) formData.append("date_expiration", newDoc.date_expiration);
    formData.append("fichier_scanne", newDoc.fichier_scanne);

    try {
      const res = await api.post("documents-ecrou/", formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      setDocuments([res.data, ...documents]);
      setOpenDocModal(false);
      setNewDoc({ type_document: "MAP", numero_document: "", parquet_emetteur: "", date_emission: "", date_expiration: "", fichier_scanne: null });
      showMessage("Document d'écrou enregistré.", "success");
    } catch (err) {
      console.error(err);
      showMessage("Erreur lors de l'enregistrement du document.", "error");
    }
  };

  const showMessage = (msg, type) => setSnackbar({ open: true, msg, type });
  const fieldStyle = { "& .MuiFilledInput-root": { borderRadius: 0, bgcolor: alpha(bc, 0.04) }, mb: 2 };

  const selectedDetenu = listeDetenus.find(d => d.id === parseInt(detenuId)) || null;

  return (
    <Box sx={{
      p: 4,
      bgcolor: theme.palette.background.default,
      minHeight: "100vh",
      position: "relative",
      overflow: "hidden"
    }}>
      {/* TRACÉ HIGH-TECH FILIGRANE : SCEAU NATIONAL EN ARRIÈRE PLAN */}
      <Box sx={{
        position: "absolute",
        right: "-5%",
        bottom: "-5%",
        width: "600px",
        height: "600px",
        opacity: isDark ? 0.03 : 0.05,
        backgroundImage: `url("${sceauRdc}")`,
        backgroundSize: "contain",
        backgroundRepeat: "no-repeat",
        pointerEvents: "none",
        zIndex: 0
      }} />
      
      {/* HEADER GOUVERNEMENTAL */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={4} sx={{ borderBottom: `4px solid ${bc}`, pb: 2, position: "relative", zIndex: 1 }}>
        <Box sx={{ position: "absolute", bottom: -4, left: 0, width: "100%", height: "4px", display: "flex" }}>
          <Box sx={{ flex: 1, bgcolor: RDC_BLUE }} /><Box sx={{ flex: 1, bgcolor: RDC_YELLOW }} /><Box sx={{ flex: 1, bgcolor: RDC_RED }} />
        </Box>

        <Box display="flex" alignItems="center" gap={2}>
          <Avatar
            src={drapeauRdc}
            alt="RDC Drapeau"
            sx={{
              width: 55,
              height: 55,
              border: `2px solid ${RDC_YELLOW}`,
              boxShadow: `0 0 10px ${alpha(RDC_BLUE, 0.5)}`
            }}
          />
          <Box>
            <Typography variant="caption" fontWeight={900} sx={{ letterSpacing: "2px", color: alpha(bc, 0.6), display: "block" }}>
              RÉPUBLIQUE DÉMOCRATIQUE DU CONGO • MINISTÈRE DE LA JUSTICE
            </Typography>
            <Typography variant="h4" fontWeight={900} sx={{ letterSpacing: "-1.5px", textTransform: "uppercase" }}>
              Système National Intégré des Écrous
            </Typography>
            {detenuId && detenuId !== "undefined" && (
              <Typography variant="h6" fontWeight={800} sx={{ color: RDC_BLUE, mt: 0.5 }}>
                DOSSIER PÉNAL : {nomDetenu.toUpperCase()}
              </Typography>
            )}
          </Box>
        </Box>

        <Button variant="outlined" onClick={() => navigate('/detenus/liste')} startIcon={<ArrowBackOutlined />} sx={{ border: `2px solid ${bc}`, color: bc, fontWeight: 900, borderRadius: 0, "&:hover": { border: `2px solid ${RDC_BLUE}`, bgcolor: alpha(RDC_BLUE, 0.1) } }}>
          RETOUR REPERTOIRE
        </Button>
      </Box>

      {/* BARRE DE RECHERCHE BLINDÉE */}
      <Paper sx={{ p: 2.5, mb: 4, border: `2px solid ${bc}`, borderRadius: 0, bgcolor: theme.palette.background.paper, position: "relative", zIndex: 1 }}>
        <Stack direction={{ xs: "column", md: "row" }} spacing={3} alignItems="center">
          <Typography variant="subtitle2" fontWeight={900} sx={{ display: 'flex', alignItems: 'center', gap: 1, whiteSpace: "nowrap", color: bc }}>
            <SearchOutlined sx={{ color: RDC_BLUE }} /> RECHERCHE BIOMÉTRIQUE / MATRICULE :
          </Typography>
          
          <Autocomplete
            fullWidth
            options={listeDetenus}
            getOptionLabel={(option) => `[${option.matricule || 'SANS MATRICULE'}] - ${option.nom?.toUpperCase()} ${option.postnom || ""} ${option.prenom || ""}`}
            value={selectedDetenu}
            onChange={(event, newValue) => {
              if (newValue) {
                navigate(`/detenus/juridique/${newValue.id}`);
              } else {
                navigate(`/detenus/juridique/undefined`);
              }
            }}
            renderInput={(params) => (
              <TextField 
                {...params} 
                label="Entrez l'identifiant unique, le nom ou le matricule de l'écroué..."
                variant="outlined" 
                sx={{ "& .MuiOutlinedInput-root": { borderRadius: 0, border: `1px solid ${alpha(bc, 0.3)}` } }}
              />
            )}
          />
        </Stack>
      </Paper>

      {/* AFFICHAGE CONDITIONNEL */}
      {(!detenuId || detenuId === "undefined") ? (
        <Box sx={{ textAlign: "center", py: 12, border: `2px dashed ${alpha(bc, 0.3)}`, bgcolor: alpha(bc, 0.01), position: "relative", zIndex: 1 }}>
           <BalanceOutlined sx={{ fontSize: 70, color: alpha(bc, 0.15), mb: 2 }} />
           <Typography variant="h5" color="textSecondary" fontWeight={900} sx={{ letterSpacing: "-0.5px" }}>
             SÉLECTIONNEZ UN COCHAGE DE DÉTENU POUR ACCÉDER AUX MODULES JUDICIAIRES
           </Typography>
        </Box>
      ) : (
        <Grid container spacing={4} sx={{ position: "relative", zIndex: 1 }}>

          {/* COLONNE GAUCHE : DOSSIER JUDICIAIRE & MOTEUR QUANTUM */}
          <Grid item xs={12} lg={7}>
            <Paper sx={{ p: 4, border: `2px solid ${bc}`, borderRadius: 0, boxShadow: "none", bgcolor: theme.palette.background.paper }}>
              <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} sx={{ borderBottom: `1px solid ${alpha(bc, 0.1)}`, pb: 1.5 }}>
                <Typography variant="h6" fontWeight={900} sx={{ display: "flex", alignItems: "center", gap: 1, color: RDC_RED }}>
                  <BalanceOutlined /> SPÉCIFICATIONS DES PRÉVENTIONS
                </Typography>
                <Button variant="contained" onClick={sauvegarderDossier} startIcon={<SaveOutlined />} sx={{ bgcolor: bc, color: theme.palette.background.paper, borderRadius: 0, fontWeight: 900, "&:hover": { bgcolor: RDC_BLUE } }}>
                  SYNCHRONISER ET CALCULER
                </Button>
              </Box>

              <Grid container spacing={2}>
                <Grid item xs={12} md={6}><TextField fullWidth name="numero_rmp" value={dossier.numero_rmp || ""} label="N° R.M.P (Registre Ministère Public)" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>
                <Grid item xs={12} md={6}><TextField fullWidth name="numero_rp" value={dossier.numero_rp || ""} label="N° R.P (Registre Public du Tribunal)" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>
                
                <Grid item xs={12} md={4}>
                  <TextField select fullWidth name="parquet_origine" label="PARQUET D'ORIGINE" value={dossier.parquet_origine || ""} onChange={handleDossierChange} variant="filled" sx={fieldStyle} InputProps={{ disableUnderline: true }}>
                    <MenuItem value="">Aucun</MenuItem>
                    {parquets.map((p) => <MenuItem key={p.id} value={p.id}>{p.nom}</MenuItem>)}
                  </TextField>
                </Grid>
                
                <Grid item xs={12} md={4}>
                  <TextField select fullWidth name="tribunal_saisi" label="TRIBUNAL JURIDIQUE" value={dossier.tribunal_saisi || ""} onChange={handleDossierChange} variant="filled" sx={fieldStyle} InputProps={{ disableUnderline: true }}>
                    <MenuItem value="">Aucun</MenuItem>
                    {tribunaux.map((t) => <MenuItem key={t.id} value={t.id}>{t.nom}</MenuItem>)}
                  </TextField>
                </Grid>
                
                <Grid item xs={12} md={4}><TextField fullWidth name="magistrat_instructeur" value={dossier.magistrat_instructeur || ""} label="OFFICIER / MAGISTRAT INSTRUCTEUR" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>

                <Grid item xs={12}><TextField fullWidth multiline rows={2} name="chef_inculpation" value={dossier.chef_inculpation || ""} label="CHEF D'INCULPATION ET INFRACTIONS RETENUES" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>
                <Grid item xs={12}><TextField fullWidth name="peine_prononcee" value={dossier.peine_prononcee || ""} label="LIBELLÉ LÉGAL DE LA PEINE (Ex: 5 Ans de Servitude Pénale Principale)" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true, startAdornment: <GavelOutlined sx={{mr:1, color: RDC_RED}}/> }} /></Grid>

                <Grid item xs={12} md={6}><TextField fullWidth type="date" name="date_faits" value={dossier.date_faits || ""} label="DATE DE COMMISSION DES FAITS" onChange={handleDossierChange} variant="filled" InputLabelProps={{ shrink: true }} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>
                <Grid item xs={12} md={6}><TextField fullWidth type="date" name="date_jugement" value={dossier.date_jugement || ""} label="DATE DE LA SENTENCE / JUGEMENT" onChange={handleDossierChange} variant="filled" InputLabelProps={{ shrink: true }} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>

                {/* 🧠 SECTION CRITIQUE : BLOC ALGORITHMIQUE DE CALCUL DE LA PEINE */}
                <Grid item xs={12}>
                  <Box sx={{ mt: 2, p: 3, border: `2px solid ${RDC_BLUE}`, bgcolor: alpha(RDC_BLUE, 0.02), position: "relative" }}>
                    <Typography variant="subtitle1" fontWeight={900} sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2, color: RDC_BLUE }}>
                      <SecurityOutlined /> PARAMÈTRES DU QUANTUM DE PEINE RECALCULÉ VIA IA / LOGIQUE MÉTIER
                    </Typography>

                    <Grid container spacing={2}>
                      <Grid item xs={12} md={12}>
                        <TextField fullWidth type="date" name="date_debut_detention" value={dossier.date_debut_detention || ""} label="DATE CRITIQUE D'INCARCÉRATION (Amigo / Mandat initial)" onChange={handleDossierChange} variant="filled" InputLabelProps={{ shrink: true }} sx={fieldStyle} InputProps={{ disableUnderline: true, startAdornment: <CalendarMonthOutlined sx={{mr:1, color: RDC_BLUE}} /> }} />
                      </Grid>
                      <Grid item xs={4}>
                        <TextField fullWidth type="number" name="peine_ans" value={dossier.peine_ans ?? 0} label="Quantum (Années)" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} />
                      </Grid>
                      <Grid item xs={4}>
                        <TextField fullWidth type="number" name="peine_mois" value={dossier.peine_mois ?? 0} label="Quantum (Mois)" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} />
                      </Grid>
                      <Grid item xs={4}>
                        <TextField fullWidth type="number" name="peine_jours" value={dossier.peine_jours ?? 0} label="Quantum (Jours)" variant="filled" onChange={handleDossierChange} sx={fieldStyle} InputProps={{ disableUnderline: true }} />
                      </Grid>
                    </Grid>

                    {/* CONSOLE DE SORTIE DU MOTEUR DE CALCUL */}
                    <Paper sx={{ mt: 2, p: 2, borderRadius: 0, border: `1px solid ${alpha(bc, 0.15)}`, bgcolor: alpha(bc, 0.02), display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <Box display="flex" alignItems="center" gap={1.5}>
                        <HourglassEmptyOutlined sx={{ color: dossier.date_expiration_peine ? RDC_RED : alpha(bc, 0.4) }} />
                        <Box>
                          <Typography variant="caption" display="block" sx={{ fontWeight: 800, color: alpha(bc, 0.5) }}>DATE DE LIBÉRATION LÉGALE AUTOMATISÉE</Typography>
                          <Typography variant="h6" fontWeight={900} sx={{ color: dossier.date_expiration_peine ? RDC_RED : bc }}>
                            {dossier.date_expiration_peine ? new Date(dossier.date_expiration_peine).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }) : "EN ATTENTE DE SYNCHRONISATION"}
                          </Typography>
                        </Box>
                      </Box>
                      {dossier.date_expiration_peine && (
                        <Chip label="SURVEILLANCE ACTIVÉE J-15" size="small" sx={{ bgcolor: RDC_RED, color: "#fff", fontWeight: 900, borderRadius: 0 }} />
                      )}
                    </Paper>
                  </Box>
                </Grid>
              </Grid>
            </Paper>
          </Grid>

          {/* COLONNE DROITE : ARCHIVES ET DOCUMENTS D'ÉCROU */}
          <Grid item xs={12} lg={5}>
            <Paper sx={{ p: 4, border: `2px solid ${bc}`, borderRadius: 0, boxShadow: "none", height: "100%", display: "flex", flexDirection: "column", bgcolor: theme.palette.background.paper }}>
              <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} sx={{ borderBottom: `1px solid ${alpha(bc, 0.1)}`, pb: 1.5 }}>
                <Typography variant="h6" fontWeight={900} sx={{ display: "flex", alignItems: "center", gap: 1, color: RDC_BLUE }}>
                  <DescriptionOutlined /> TITRES D'ÉCROU PHYSILOGIQUES
                </Typography>
                <Button variant="contained" onClick={() => setOpenDocModal(true)} startIcon={<UploadFileOutlined />} sx={{ bgcolor: RDC_BLUE, borderRadius: 0, fontWeight: 900, "&:hover": { bgcolor: bc, color: theme.palette.background.paper } }}>
                  NUMÉRISER UN TITRE
                </Button>
              </Box>

              <TableContainer sx={{ flexGrow: 1, border: `1px solid ${alpha(bc, 0.15)}`, bgcolor: theme.palette.background.paper }}>
                <Table size="small">
                  <TableHead sx={{ bgcolor: alpha(bc, 0.03) }}>
                    <TableRow>
                      <TableCell sx={{ fontWeight: 900, borderBottom: `2px solid ${bc}` }}>NATURE & RÉFÉRENCE</TableCell>
                      <TableCell sx={{ fontWeight: 900, borderBottom: `2px solid ${bc}` }}>DATES MUTATIONS</TableCell>
                      <TableCell align="right" sx={{ fontWeight: 900, borderBottom: `2px solid ${bc}` }}>FICHIERS</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {documents.length === 0 ? (
                      <TableRow><TableCell colSpan={3} align="center" sx={{ py: 4, fontWeight: 700, color: alpha(bc, 0.4) }}>Aucune archive numérisée sur ce dossier.</TableCell></TableRow>
                    ) : (
                      documents.map((doc) => (
                        <TableRow key={doc.id} sx={{ "&:hover": { bgcolor: alpha(RDC_BLUE, 0.02) } }}>
                          <TableCell>
                            <Typography variant="body2" fontWeight={900}>{doc.type_document}</Typography>
                            <Typography variant="caption" sx={{ fontFamily: "monospace", bgcolor: alpha(bc, 0.05), px: 0.5, py: 0.2 }}>Réf: {doc.numero_document}</Typography>
                          </TableCell>
                          <TableCell>
                            <Typography variant="caption" display="block" fontWeight={600}>Signature : {doc.date_emission}</Typography>
                            {doc.date_expiration && (
                              <Chip size="small" label={`Caducité: ${doc.date_expiration}`} sx={{ height: 18, fontSize: "9px", bgcolor: alpha(RDC_RED, 0.08), color: RDC_RED, fontWeight: 800, borderRadius: 0 }} />
                            )}
                          </TableCell>
                          <TableCell align="right">
                            <Button size="small" variant="text" href={doc.fichier_scanne} target="_blank" sx={{ color: RDC_BLUE, fontWeight: 900, borderBottom: `1px solid transparent`, "&:hover": { borderBottom: `1px solid ${RDC_BLUE}` } }}>CONSULTER</Button>
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
            </Paper>
          </Grid>
        </Grid>
      )}

      {/* MODAL : AJOUT DE DOCUMENT */}
      <Dialog open={openDocModal} onClose={() => setOpenDocModal(false)} maxWidth="sm" fullWidth PaperProps={{ sx: { borderRadius: 0, border: `3px solid ${bc}`, p: 1 } }}>
        <DialogTitle sx={{ fontWeight: 900, bgcolor: alpha(bc, 0.02), textTransform: "uppercase", letterSpacing: "-0.5px" }}>NUMÉRISATION ET ATTACHEMENT D'UN TITRE DE DÉTENTION</DialogTitle>
        <DialogContent dividers sx={{ border: "none" }}>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <TextField select fullWidth name="type_document" label="TYPE DE DOCUMENT REÇU" value={newDoc.type_document} onChange={handleDocChange} variant="filled" sx={fieldStyle} InputProps={{ disableUnderline: true }}>
                {TYPE_DOC_CHOICES.map(option => <MenuItem key={option.value} value={option.value}>{option.label}</MenuItem>)}
              </TextField>
            </Grid>
            <Grid item xs={12} md={6}><TextField fullWidth name="numero_document" label="RÉFÉRENCE UNIQUE (N° Écrit)" value={newDoc.numero_document} onChange={handleDocChange} variant="filled" sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>
            <Grid item xs={12} md={6}>
              <TextField select fullWidth name="parquet_emetteur" label="AUTORITÉ ÉMETTRICE" value={newDoc.parquet_emetteur} onChange={handleDocChange} variant="filled" sx={fieldStyle} InputProps={{ disableUnderline: true }}>
                <MenuItem value="">Aucun</MenuItem>
                {parquets.map((p) => <MenuItem key={p.id} value={p.id}>{p.nom}</MenuItem>)}
              </TextField>
            </Grid>
            <Grid item xs={12} md={6}><TextField fullWidth type="date" name="date_emission" label="DATE DE RECONNAISSANCE / SIGNATURE" value={newDoc.date_emission} onChange={handleDocChange} variant="filled" InputLabelProps={{ shrink: true }} sx={fieldStyle} InputProps={{ disableUnderline: true }} /></Grid>
            <Grid item xs={12} md={6}><TextField fullWidth type="date" name="date_expiration" label="DATE D'EXPIRATION DU TITRE" value={newDoc.date_expiration} onChange={handleDocChange} variant="filled" InputLabelProps={{ shrink: true }} sx={fieldStyle} InputProps={{ disableUnderline: true }} helperText="Crucial pour la validité des MAP et ODP" /></Grid>
            
            <Grid item xs={12}>
              <Button fullWidth component="label" variant="outlined" startIcon={<UploadFileOutlined sx={{ color: RDC_BLUE }} />} sx={{ border: `2px dashed ${RDC_BLUE}`, color: bc, py: 3, borderRadius: 0, fontWeight: 900, bgcolor: alpha(RDC_BLUE, 0.01), "&:hover": { bgcolor: alpha(RDC_BLUE, 0.04) } }}>
                {newDoc.fichier_scanne ? `FICHIER CHARGÉ : ${newDoc.fichier_scanne.name.toUpperCase()}` : "SÉLECTIONNER LE MANDAT OU JUGEMENT SCANNÉ (PDF / IMAGES)"}
                <input type="file" hidden accept=".pdf,image/*" onChange={handleFileChange} />
              </Button>
            </Grid>
          </Grid>
        </DialogContent>
        <Divider sx={{ borderBottomSize: "2px", borderColor: bc }} />
        <DialogActions sx={{ p: 2, bgcolor: alpha(bc, 0.01) }}>
          <Button onClick={() => setOpenDocModal(false)} sx={{ color: bc, fontWeight: 900, borderRadius: 0 }}>RÉVOQUER</Button>
          <Button onClick={ajouterDocument} variant="contained" sx={{ bgcolor: RDC_BLUE, color: "#fff", borderRadius: 0, fontWeight: 900, "&:hover": { bgcolor: bc } }}>SCELLER LE DOCUMENT EN BASE</Button>
        </DialogActions>
      </Dialog>

      {/* SNACKBAR NOTIFICATIONS */}
      <Snackbar open={snackbar.open} autoHideDuration={4000} onClose={() => setSnackbar({ ...snackbar, open: false })}>
        <Alert severity={snackbar.type} sx={{ borderRadius: 0, fontWeight: 900, border: `2px solid ${bc}`, bgcolor: theme.palette.background.paper, color: bc }}>{snackbar.msg}</Alert>
      </Snackbar>

    </Box>
  );
};

export default GestionJudiciaire;