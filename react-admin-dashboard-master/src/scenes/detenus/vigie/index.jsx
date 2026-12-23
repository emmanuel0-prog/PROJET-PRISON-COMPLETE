import React, { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Grid,
  MenuItem,
  Paper,
  Snackbar,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import {
  AssignmentTurnedInOutlined,
  FactCheckOutlined,
  GavelOutlined,
  RefreshOutlined,
  ScheduleOutlined,
  ShieldOutlined,
} from "@mui/icons-material";
import api from "../../../api";

const NATIONAL_ROLES = new Set(["ADMIN", "MINISTRE", "INSPECTEUR"]);
const today = () => new Date().toISOString().slice(0, 10);
const fullName = (row) =>
  [row.nom, row.postnom, row.prenom].filter(Boolean).join(" ");

const VigieProcedurale = () => {
  const [user] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "{}");
    } catch {
      return {};
    }
  });
  const national = Boolean(user.is_superuser)
    || NATIONAL_ROLES.has(String(user.role || "").toUpperCase());
  const [data, setData] = useState(null);
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [notice, setNotice] = useState("");
  const [noticeError, setNoticeError] = useState(false);
  const [taskAlert, setTaskAlert] = useState(null);
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDescription, setTaskDescription] = useState("");
  const [taskDate, setTaskDate] = useState(today());
  const [taskAssignee, setTaskAssignee] = useState("");
  const [verifyAlert, setVerifyAlert] = useState(null);
  const [decision, setDecision] = useState("VALIDE");
  const [decisionNote, setDecisionNote] = useState("");
  const [extensionAlert, setExtensionAlert] = useState(null);
  const [extensionDocument, setExtensionDocument] = useState("");
  const [extensionToVerify, setExtensionToVerify] = useState(null);
  const [extensionDecision, setExtensionDecision] = useState("VALIDEE");
  const [extensionNote, setExtensionNote] = useState("");
  const [closingTask, setClosingTask] = useState(null);
  const [resolution, setResolution] = useState("");

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError("");
      try {
        const response = await api.get(
          national ? "/vigie-procedurale/nationale/" : "/vigie-procedurale/"
        );
        let staff = [];
        if (!national) {
          const staffResponse = await api.get("/vigie-taches/agents/");
          staff = Array.isArray(staffResponse.data) ? staffResponse.data : [];
        }
        if (active) {
          setData(response.data);
          setAgents(staff);
        }
      } catch (requestError) {
        if (active) {
          setError(
            requestError.response?.data?.detail
              || requestError.response?.data?.error
              || "Impossible de charger la Vigie procédurale."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    };

    const verifyExtension = async () => {
      if (!extensionToVerify) return;
      try {
        await api.post(
          `/vigie-prolongations/${extensionToVerify.id}/verifier/`,
          { decision: extensionDecision, note: extensionNote }
        );
        setExtensionToVerify(null);
        setExtensionNote("");
        notify(extensionDecision === "VALIDEE" ? "Prolongation vérifiée." : "Prolongation rejetée; une tâche de régularisation a été créée.");
        setRefreshKey((value) => value + 1);
      } catch (requestError) {
        notify(
          requestError.response?.data?.detail
          || requestError.response?.data?.document_initial?.[0]
          || requestError.response?.data?.document_prolongation?.[0]
          || "La vérification de la prolongation n’a pas abouti.",
          true
        );
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [national, refreshKey]);

  const alerts = data?.alertes || [];
  const tasks = data?.taches || [];
  const documents = data?.documents || [];
  const nationalRows = data?.etablissements || [];
  const availableExtensions = useMemo(() => {
    if (!extensionAlert) return [];
    return documents.filter((document) =>
      document.detenu_id === extensionAlert.detenu_id
      && document.id !== extensionAlert.document_id
      && document.a_fichier
      && document.verification_statut !== "REJETE"
      && document.date_expiration
      && extensionAlert.date_expiration
      && document.date_expiration > extensionAlert.date_expiration
      && document.date_emission >= extensionAlert.document_date_emission
    );
  }, [documents, extensionAlert]);
  const notify = (message, isError = false) => {
    setNotice(message);
    setNoticeError(isError);
  };

  const createTask = async () => {
    if (!taskAlert || !taskTitle.trim()) return;
    try {
      await api.post("/vigie-taches/", {
        detenu: taskAlert.detenu_id,
        document: taskAlert.document_id || null,
        type_tache: taskAlert.document_id ? "SUIVRE_ECHEANCE" : "AUTRE",
        titre: taskTitle.trim(),
        description: taskDescription.trim(),
        niveau: taskAlert.niveau || "ATTENTION",
        date_echeance: taskDate || null,
        assigne_a: taskAssignee || null,
      });
      setTaskAlert(null);
      setTaskTitle("");
      setTaskDescription("");
      setTaskAssignee("");
      notify("Tâche de suivi créée.");
      setRefreshKey((value) => value + 1);
    } catch (requestError) {
      notify(
        requestError.response?.data?.detail
        || "La tâche n’a pas pu être créée.",
        true
      );
    }
  };

  const verifyDocument = async () => {
    if (!verifyAlert) return;
    try {
      await api.post(
        `/documents-ecrou/${verifyAlert.document_id}/verifier/`,
        { decision, note: decisionNote }
      );
      setVerifyAlert(null);
      setDecisionNote("");
      notify(decision === "VALIDE" ? "Pièce vérifiée." : "Pièce rejetée; une tâche de régularisation a été créée.");
      setRefreshKey((value) => value + 1);
    } catch (requestError) {
      notify(
        requestError.response?.data?.detail
        || requestError.response?.data?.note?.[0]
        || "La vérification n’a pas abouti.",
        true
      );
    }
  };

  const linkExtension = async () => {
    if (!extensionAlert || !extensionDocument) return;
    try {
      await api.post("/vigie-prolongations/", {
        document_initial: extensionAlert.document_id,
        document_prolongation: Number(extensionDocument),
      });
      setExtensionAlert(null);
      setExtensionDocument("");
      notify("Prolongation liée. Elle reste en attente d’une vérification indépendante.");
      setRefreshKey((value) => value + 1);
    } catch (requestError) {
      notify(
        requestError.response?.data?.detail
        || "La prolongation n’a pas pu être liée. Vérifiez le site, les dates et les pièces.",
        true
      );
    }
  };

  const updateTask = async (task, changes) => {
    try {
      await api.patch(`/vigie-taches/${task.id}/`, changes);
      notify("Tâche mise à jour.");
      setRefreshKey((value) => value + 1);
    } catch (requestError) {
      notify(
        requestError.response?.data?.detail
        || requestError.response?.data?.resolution?.[0]
        || "La tâche n’a pas pu être mise à jour.",
        true
      );
    }
  };

  const finishTask = async () => {
    if (!closingTask || !resolution.trim()) return;
    await updateTask(closingTask, { statut: "TERMINEE", resolution: resolution.trim() });
    setClosingTask(null);
    setResolution("");
  };

  if (loading) {
    return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;
  }

  return (
    <Box sx={{ p: { xs: 2, md: 4 }, bgcolor: "background.default", minHeight: "100vh" }}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        justifyContent="space-between"
        alignItems={{ xs: "stretch", md: "center" }}
        spacing={2}
        mb={3}
      >
        <Box>
          <Typography variant="overline" color="primary" fontWeight={800}>
            Ministère de la Justice — RDC
          </Typography>
          <Typography variant="h4" fontWeight={900} display="flex" alignItems="center" gap={1}>
            <ShieldOutlined color="primary" fontSize="large" />
            Vigie des garanties procédurales
          </Typography>
          <Typography color="text.secondary">
            {national
              ? "Indicateurs agrégés par établissement et province."
              : "Pièces, échéances et tâches à vérifier par le greffe et la direction."}
          </Typography>
        </Box>
        <Button
          variant="outlined"
          startIcon={<RefreshOutlined />}
          onClick={() => setRefreshKey((value) => value + 1)}
        >
          Actualiser
        </Button>
      </Stack>

      <Alert severity="info" sx={{ mb: 3 }}>
        Les dates sont reprises des pièces enregistrées. Les alertes ne déterminent pas la légalité d’une détention et ne constituent jamais une autorisation de libération. Toute décision relève d’un agent habilité et des pièces officielles.
      </Alert>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      {national ? (
        <NationalSummary rows={nationalRows} />
      ) : (
        <>
          <Grid container spacing={2} mb={3}>
            {[
              ["CRITIQUES", data?.indicateurs?.critique || 0, "error", <GavelOutlined />],
              ["URGENTES", data?.indicateurs?.urgent || 0, "warning", <ScheduleOutlined />],
              ["À SURVEILLER", data?.indicateurs?.attention || 0, "info", <FactCheckOutlined />],
              ["TÂCHES OUVERTES", data?.indicateurs?.taches_ouvertes || 0, "primary", <AssignmentTurnedInOutlined />],
            ].map(([label, count, color, icon]) => (
              <Grid item xs={12} sm={6} lg={3} key={label}>
                <Paper sx={{ p: 2.5, height: "100%", border: "1px solid", borderColor: "divider" }}>
                  <Stack direction="row" justifyContent="space-between" alignItems="center">
                    <Box>
                      <Typography variant="caption" color="text.secondary" fontWeight={800}>{label}</Typography>
                      <Typography variant="h4" fontWeight={900}>{count}</Typography>
                    </Box>
                    <Box sx={{ color: `${color}.main` }}>{icon}</Box>
                  </Stack>
                </Paper>
              </Grid>
            ))}
          </Grid>

          <Paper sx={{ p: 2, mb: 3, border: "1px solid", borderColor: "divider" }}>
            <Typography variant="h6" fontWeight={850} mb={1}>Alertes à examiner</Typography>
            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Niveau / motif</TableCell>
                    <TableCell>Personne détenue</TableCell>
                    <TableCell>Pièce et échéance</TableCell>
                    <TableCell align="right">Suivi</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {alerts.length === 0 ? (
                    <TableRow><TableCell colSpan={4} align="center">Aucune alerte à afficher pour cet établissement.</TableCell></TableRow>
                  ) : alerts.map((alert) => (
                    <TableRow key={alert.id} hover>
                      <TableCell>
                        <Stack alignItems="flex-start" spacing={0.5}>
                          <SeverityChip level={alert.niveau} />
                          <Typography variant="body2" fontWeight={750}>{alert.titre}</Typography>
                          <Typography variant="caption" color="text.secondary">{alert.detail}</Typography>
                        </Stack>
                      </TableCell>
                      <TableCell>
                        <Typography fontWeight={750}>{alert.detenu_nom_complet}</Typography>
                        <Typography variant="caption" color="text.secondary">{alert.detenu_matricule || "Matricule non renseigné"}</Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">{alert.reference_document || "Aucune référence enregistrée"}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {alert.date_expiration ? `Échéance : ${formatDate(alert.date_expiration)}` : "Échéance à confirmer"}
                        </Typography>
                      </TableCell>
                      <TableCell align="right">
                        <Stack direction={{ xs: "column", lg: "row" }} justifyContent="flex-end" spacing={1}>
                          {alert.extension_id && alert.verification_statut !== "VALIDE" && (
                            <Button size="small" onClick={() => {
                              setExtensionToVerify({ id: alert.extension_id, title: alert.titre });
                              setExtensionDecision("VALIDEE");
                              setExtensionNote("");
                            }}>
                              Vérifier prolongation
                            </Button>
                          )}
                          {!alert.extension_id && alert.document_id && alert.verification_statut !== "VALIDE" && (
                            <Button size="small" onClick={() => {
                              setVerifyAlert(alert);
                              setDecision("VALIDE");
                              setDecisionNote("");
                            }}>
                              Vérifier
                            </Button>
                          )}
                          {!alert.extension_id && alert.document_id && alert.verification_statut === "VALIDE" && (
                            <Button size="small" onClick={() => {
                              setExtensionAlert(alert);
                              setExtensionDocument("");
                            }}>
                              Lier une prolongation
                            </Button>
                          )}
                          <Button size="small" variant="outlined" onClick={() => {
                            setTaskAlert(alert);
                            setTaskTitle(`Suivi — ${alert.titre}`);
                            setTaskDescription(alert.detail);
                            setTaskDate(today());
                          }}>
                            Créer tâche
                          </Button>
                        </Stack>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>

          <Paper sx={{ p: 2, border: "1px solid", borderColor: "divider" }}>
            <Typography variant="h6" fontWeight={850} mb={1}>Tâches du greffe et de la direction</Typography>
            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Tâche</TableCell>
                    <TableCell>Détenu / pièce</TableCell>
                    <TableCell>Échéance / niveau</TableCell>
                    <TableCell>Responsable</TableCell>
                    <TableCell align="right">Action</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {tasks.length === 0 ? (
                    <TableRow><TableCell colSpan={5} align="center">Aucune tâche ouverte.</TableCell></TableRow>
                  ) : tasks.map((task) => (
                    <TableRow key={task.id} hover>
                      <TableCell>
                        <Typography fontWeight={750}>{task.titre}</Typography>
                        <Typography variant="caption" color="text.secondary">{task.description}</Typography>
                      </TableCell>
                      <TableCell>
                        <Typography>{task.detenu_nom_complet}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {task.detenu_matricule} {task.document_reference ? `• ${task.document_reference}` : ""}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">{task.date_echeance ? formatDate(task.date_echeance) : "À planifier"}</Typography>
                        <SeverityChip level={task.niveau} />
                      </TableCell>
                      <TableCell sx={{ minWidth: 180 }}>
                        <TextField
                          select
                          size="small"
                          fullWidth
                          label="Non assignée"
                          value={task.assigne_a || ""}
                          onChange={(event) => updateTask(task, { assigne_a: event.target.value || null })}
                        >
                          <MenuItem value="">Non assignée</MenuItem>
                          {agents.map((agent) => (
                            <MenuItem key={agent.id} value={agent.id}>
                              {agent.nom_complet} — {agent.role}
                            </MenuItem>
                          ))}
                        </TextField>
                      </TableCell>
                      <TableCell align="right">
                        <Stack direction="row" justifyContent="flex-end" spacing={1}>
                          {task.statut === "OUVERTE" && (
                            <Button size="small" onClick={() => updateTask(task, { statut: "EN_COURS" })}>Prendre en charge</Button>
                          )}
                          <Button size="small" variant="contained" disabled={task.statut === "TERMINEE"} onClick={() => {
                            setClosingTask(task);
                            setResolution("");
                          }}>
                            Terminer
                          </Button>
                        </Stack>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>

          <Paper sx={{ p: 2, mt: 3, border: "1px solid", borderColor: "divider" }}>
            <Typography variant="h6" fontWeight={850} mb={1}>Prolongations enregistrées</Typography>
            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Détenu</TableCell>
                    <TableCell>Pièce initiale</TableCell>
                    <TableCell>Pièce de prolongation</TableCell>
                    <TableCell>Nouvelle date inscrite</TableCell>
                    <TableCell>Vérification</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {(data?.prolongations || []).length === 0 ? (
                    <TableRow><TableCell colSpan={5} align="center">Aucune prolongation liée.</TableCell></TableRow>
                  ) : data.prolongations.map((extension) => (
                    <TableRow key={extension.id}>
                      <TableCell>{extension.detenu_nom_complet} ({extension.detenu_matricule})</TableCell>
                      <TableCell>{extension.reference_initiale}</TableCell>
                      <TableCell>{extension.reference_prolongation}</TableCell>
                      <TableCell>{formatDate(extension.date_expiration_prolongee)}</TableCell>
                      <TableCell>
                        <Stack direction="row" spacing={1} alignItems="center">
                          <SeverityChip level={extension.statut_verification === "VALIDEE" ? "INFORMATION" : "URGENT"} label={extension.statut_verification} />
                          {extension.statut_verification !== "VALIDEE" && (
                            <Button size="small" onClick={() => {
                              setExtensionToVerify(extension);
                              setExtensionDecision("VALIDEE");
                              setExtensionNote("");
                            }}>
                              Vérifier
                            </Button>
                          )}
                        </Stack>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </>
      )}

      <Dialog open={Boolean(taskAlert)} onClose={() => setTaskAlert(null)} fullWidth maxWidth="sm">
        <DialogTitle>Créer une tâche de suivi</DialogTitle>
        <DialogContent>
          <TextField fullWidth margin="normal" label="Titre" value={taskTitle} onChange={(event) => setTaskTitle(event.target.value)} />
          <TextField fullWidth margin="normal" multiline minRows={2} label="Consigne" value={taskDescription} onChange={(event) => setTaskDescription(event.target.value)} />
          <TextField fullWidth margin="normal" type="date" label="Date de suivi" value={taskDate} onChange={(event) => setTaskDate(event.target.value)} InputLabelProps={{ shrink: true }} />
          <TextField fullWidth select margin="normal" label="Assigner à" value={taskAssignee} onChange={(event) => setTaskAssignee(event.target.value)}>
            <MenuItem value="">File commune</MenuItem>
            {agents.map((agent) => <MenuItem key={agent.id} value={agent.id}>{agent.nom_complet} — {agent.role}</MenuItem>)}
          </TextField>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTaskAlert(null)}>Annuler</Button>
          <Button variant="contained" onClick={createTask} disabled={!taskTitle.trim()}>Créer la tâche</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(extensionToVerify)} onClose={() => setExtensionToVerify(null)} fullWidth maxWidth="sm">
        <DialogTitle>Vérification humaine de la prolongation</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mt: 1, mb: 2 }}>
            La nouvelle échéance ne remplacera la précédente qu’après validation de la prolongation et de sa pièce officielle. Le créateur ne peut pas valider son propre enregistrement.
          </Alert>
          <Typography variant="body2" mb={2}>{extensionToVerify?.title || extensionToVerify?.reference_prolongation}</Typography>
          <TextField fullWidth select label="Décision" value={extensionDecision} onChange={(event) => setExtensionDecision(event.target.value)}>
            <MenuItem value="VALIDEE">Prolongation vérifiée</MenuItem>
            <MenuItem value="REJETEE">À régulariser</MenuItem>
          </TextField>
          <TextField fullWidth multiline minRows={3} margin="normal" label={extensionDecision === "REJETEE" ? "Motif requis" : "Note de vérification"} value={extensionNote} onChange={(event) => setExtensionNote(event.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setExtensionToVerify(null)}>Annuler</Button>
          <Button variant="contained" color={extensionDecision === "REJETEE" ? "error" : "primary"} onClick={verifyExtension} disabled={extensionDecision === "REJETEE" && !extensionNote.trim()}>
            Enregistrer la vérification
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(verifyAlert)} onClose={() => setVerifyAlert(null)} fullWidth maxWidth="sm">
        <DialogTitle>Vérification humaine de la pièce</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mt: 1, mb: 2 }}>
            Confirmez uniquement après comparaison avec la pièce officielle. Le créateur ne peut pas valider son propre enregistrement.
          </Alert>
          <TextField fullWidth select label="Décision de vérification" value={decision} onChange={(event) => setDecision(event.target.value)}>
            <MenuItem value="VALIDE">Pièce vérifiée</MenuItem>
            <MenuItem value="REJETE">À régulariser</MenuItem>
          </TextField>
          <TextField fullWidth multiline minRows={3} margin="normal" label={decision === "REJETE" ? "Motif requis" : "Note de vérification"} value={decisionNote} onChange={(event) => setDecisionNote(event.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setVerifyAlert(null)}>Annuler</Button>
          <Button variant="contained" color={decision === "REJETE" ? "error" : "primary"} onClick={verifyDocument} disabled={decision === "REJETE" && !decisionNote.trim()}>
            Enregistrer la vérification
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(extensionAlert)} onClose={() => setExtensionAlert(null)} fullWidth maxWidth="sm">
        <DialogTitle>Lier une pièce de prolongation</DialogTitle>
        <DialogContent>
          <Alert severity="info" sx={{ mt: 1, mb: 2 }}>
            Enregistrez d’abord la nouvelle pièce dans les documents d’écrou. La nouvelle échéance ne sera prise en compte qu’après une vérification par un autre agent habilité.
          </Alert>
          <Typography variant="body2" mb={1}>
            Titre initial : {extensionAlert?.reference_document || "—"} — {extensionAlert?.detenu_nom_complet}
          </Typography>
          <TextField fullWidth select label="Nouvelle pièce ODP" value={extensionDocument} onChange={(event) => setExtensionDocument(event.target.value)}>
            {availableExtensions.map((document) => (
              <MenuItem key={document.id} value={document.id}>
                {document.numero_document} — {document.detenu_nom_complet} — {document.date_expiration ? formatDate(document.date_expiration) : "sans échéance"}
              </MenuItem>
            ))}
          </TextField>
          {availableExtensions.length === 0 && (
            <Alert severity="warning" sx={{ mt: 2 }}>Aucune autre pièce ODP du même détenu n’est disponible.</Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setExtensionAlert(null)}>Annuler</Button>
          <Button variant="contained" onClick={linkExtension} disabled={!extensionDocument}>Lier et demander vérification</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(closingTask)} onClose={() => setClosingTask(null)} fullWidth maxWidth="sm">
        <DialogTitle>Clôturer la tâche</DialogTitle>
        <DialogContent>
          <TextField fullWidth multiline minRows={3} margin="normal" label="Résultat / suite donnée" value={resolution} onChange={(event) => setResolution(event.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setClosingTask(null)}>Annuler</Button>
          <Button variant="contained" onClick={finishTask} disabled={!resolution.trim()}>Enregistrer le résultat</Button>
        </DialogActions>
      </Dialog>

      <Snackbar open={Boolean(notice)} autoHideDuration={6000} onClose={() => setNotice("")}>
        <Alert severity={noticeError ? "error" : "success"} onClose={() => setNotice("")}>
          {notice}
        </Alert>
      </Snackbar>
    </Box>
  );
};

const NationalSummary = ({ rows }) => (
  <>
    <Grid container spacing={2} mb={3}>
      <Grid item xs={12} md={4}>
        <Paper sx={{ p: 2.5, border: "1px solid", borderColor: "divider" }}>
          <Typography variant="caption" color="text.secondary" fontWeight={800}>ÉTABLISSEMENTS</Typography>
          <Typography variant="h4" fontWeight={900}>{rows.length}</Typography>
        </Paper>
      </Grid>
      <Grid item xs={12} md={4}>
        <Paper sx={{ p: 2.5, border: "1px solid", borderColor: "divider" }}>
          <Typography variant="caption" color="text.secondary" fontWeight={800}>DOSSIERS À EXAMINER</Typography>
          <Typography variant="h4" fontWeight={900}>{rows.reduce((sum, row) => sum + row.dossiers_a_verifier, 0)}</Typography>
        </Paper>
      </Grid>
      <Grid item xs={12} md={4}>
        <Paper sx={{ p: 2.5, border: "1px solid", borderColor: "error.main" }}>
          <Typography variant="caption" color="error.main" fontWeight={800}>ALERTES CRITIQUES</Typography>
          <Typography variant="h4" fontWeight={900}>{rows.reduce((sum, row) => sum + row.critiques, 0)}</Typography>
        </Paper>
      </Grid>
    </Grid>
    <Paper sx={{ p: 2, border: "1px solid", borderColor: "divider" }}>
      <Typography variant="h6" fontWeight={850} mb={1}>Synthèse nationale par province et établissement</Typography>
      <TableContainer>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Province</TableCell>
              <TableCell>Établissement</TableCell>
              <TableCell>Dossiers à examiner</TableCell>
              <TableCell>Critiques</TableCell>
              <TableCell>Urgentes</TableCell>
              <TableCell>À surveiller</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={row.etablissement_id}>
                <TableCell>{row.province || "—"}</TableCell>
                <TableCell>{row.etablissement}</TableCell>
                <TableCell>{row.dossiers_a_verifier}</TableCell>
                <TableCell><SeverityChip level="CRITIQUE" label={row.critiques} /></TableCell>
                <TableCell><SeverityChip level="URGENT" label={row.urgentes} /></TableCell>
                <TableCell><SeverityChip level="ATTENTION" label={row.attention} /></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Paper>
  </>
);

const SeverityChip = ({ level, label }) => {
  const color = level === "CRITIQUE" ? "error" : level === "URGENT" ? "warning" : level === "INFORMATION" ? "success" : "info";
  return <Chip size="small" color={color} label={label || level} />;
};

const formatDate = (value) => {
  if (!value) return "—";
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleDateString("fr-FR");
};

export default VigieProcedurale;
