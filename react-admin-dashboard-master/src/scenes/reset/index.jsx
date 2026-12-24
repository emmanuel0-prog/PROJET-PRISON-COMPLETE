import React, { useState } from "react";
import api from "../../api";
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  InputAdornment,
  Paper,
  Snackbar,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { ArrowBackRounded, LockResetRounded, LockOutlined, PersonOutline, VpnKeyOutlined } from "@mui/icons-material";
import sceauRdc from "../../assets/gouvernement rdc.png";
import drapeauRdc from "../../assets/rdc.png";

const ResetPassword = () => {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({ identifier: "", otp: "", newPassword: "", confirmPassword: "" });
  const [notice, setNotice] = useState({ open: false, message: "", severity: "success" });

  const notify = (message, severity = "success") => setNotice({ open: true, message, severity });

  const submit = async () => {
    if (step === 1 && !form.identifier) return notify("Saisissez votre identifiant ou votre adresse électronique.", "warning");
    if (step === 2) {
      if (form.otp.length !== 6) return notify("Le code doit contenir six chiffres.", "warning");
      if (form.newPassword.length < 6) return notify("Le nouveau mot de passe doit contenir au moins six caractères.", "warning");
      if (form.newPassword !== form.confirmPassword) return notify("Les mots de passe ne correspondent pas.", "error");
    }

    setLoading(true);
    try {
      if (step === 1) {
        await api.post("password-reset/request/", { identifier: form.identifier });
        setStep(2);
        notify("Si ce compte est associé à cette adresse, un code a été envoyé.", "info");
      } else {
        await api.post("password-reset/confirm/", {
          identifier: form.identifier,
          otp: form.otp.trim(),
          new_password: form.newPassword,
        });
        notify("Mot de passe réinitialisé avec succès.");
        window.setTimeout(() => { window.location.href = "/login"; }, 900);
      }
    } catch (error) {
      notify(error.response?.data?.error || error.response?.data?.detail || "Impossible de traiter la demande.", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "#F3F6FA", display: "grid", placeItems: "center", p: { xs: 2, md: 4 } }}>
      <Paper elevation={0} sx={{ width: "min(920px, 100%)", minHeight: 570, display: "grid", gridTemplateColumns: { xs: "1fr", md: "42% 58%" }, borderRadius: "18px", overflow: "hidden", border: "1px solid #DDE6EF", boxShadow: "0 24px 70px rgba(21,38,60,.14)" }}>
        <Box sx={{ p: { xs: 3, md: 4.5 }, color: "#fff", background: "linear-gradient(145deg,#00284D,#003366 72%,#0055A4)" }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <Box component="img" src={sceauRdc} alt="Sceau RDC" sx={{ width: 70, height: 70, bgcolor: "#fff", borderRadius: "50%", p: 0.6 }} />
            <Box component="img" src={drapeauRdc} alt="Drapeau RDC" sx={{ width: 48, height: 32, objectFit: "cover", borderRadius: "4px" }} />
          </Stack>
          <Box mt={{ xs: 5, md: 13 }}>
            <LockResetRounded sx={{ color: "#F7D117", fontSize: 42, mb: 2 }} />
            <Typography sx={{ fontSize: { xs: 27, md: 34 }, fontWeight: 850, lineHeight: 1.15 }}>
              Récupération du compte
            </Typography>
            <Typography sx={{ mt: 2, color: "rgba(255,255,255,.78)", lineHeight: 1.7 }}>
              Réinitialisez votre accès à l’application nationale en toute sécurité.
            </Typography>
          </Box>
        </Box>

        <Box sx={{ p: { xs: 3, sm: 5 }, display: "flex", alignItems: "center" }}>
          <Box width="100%">
            <Button href="/login" startIcon={<ArrowBackRounded />} sx={{ mb: 2, px: 0, color: "text.secondary" }}>
              Retour à la connexion
            </Button>
            <Typography variant="overline" sx={{ color: "primary.main", fontWeight: 850, letterSpacing: ".12em" }}>
              Étape {step} sur 2
            </Typography>
            <Typography variant="h4" sx={{ mt: 0.5, mb: 1, fontWeight: 850 }}>
              {step === 1 ? "Identifier le compte" : "Créer un nouveau mot de passe"}
            </Typography>
            <Typography color="text.secondary" sx={{ mb: 3.5, lineHeight: 1.6 }}>
              {step === 1
                ? "Utilisez l’identifiant ou l’adresse enregistrée sur votre compte."
                : "Saisissez le code reçu puis choisissez un nouveau mot de passe. Si vous ne le recevez pas, vérifiez les courriers indésirables ou contactez l’administrateur."}
            </Typography>

            <Stack spacing={2}>
              {step === 1 ? (
                <TextField
                  label="Identifiant ou adresse électronique"
                  value={form.identifier}
                  onChange={(event) => setForm((value) => ({ ...value, identifier: event.target.value }))}
                  onKeyDown={(event) => event.key === "Enter" && submit()}
                  fullWidth
                  InputProps={{ startAdornment: <InputAdornment position="start"><PersonOutline sx={{ fontSize: 20 }} /></InputAdornment> }}
                />
              ) : (
                <>
                  <TextField
                    label="Code de vérification"
                    value={form.otp}
                    onChange={(event) => setForm((value) => ({ ...value, otp: event.target.value.replace(/\D/g, "").slice(0, 6) }))}
                    fullWidth
                    inputProps={{ inputMode: "numeric", maxLength: 6, style: { letterSpacing: "0.5em", textAlign: "center", fontWeight: 850 } }}
                    InputProps={{ startAdornment: <InputAdornment position="start"><VpnKeyOutlined /></InputAdornment> }}
                  />
                  <TextField
                    label="Nouveau mot de passe"
                    type="password"
                    value={form.newPassword}
                    onChange={(event) => setForm((value) => ({ ...value, newPassword: event.target.value }))}
                    fullWidth
                    InputProps={{ startAdornment: <InputAdornment position="start"><LockOutlined /></InputAdornment> }}
                  />
                  <TextField
                    label="Confirmer le mot de passe"
                    type="password"
                    value={form.confirmPassword}
                    onChange={(event) => setForm((value) => ({ ...value, confirmPassword: event.target.value }))}
                    onKeyDown={(event) => event.key === "Enter" && submit()}
                    fullWidth
                    InputProps={{ startAdornment: <InputAdornment position="start"><LockOutlined /></InputAdornment> }}
                  />
                </>
              )}
            </Stack>

            <Button fullWidth size="large" onClick={submit} disabled={loading} sx={{ mt: 3, height: 48 }}>
              {loading ? <CircularProgress size={22} color="inherit" /> : step === 1 ? "Envoyer le code" : "Réinitialiser le mot de passe"}
            </Button>
          </Box>
        </Box>
      </Paper>
      <Snackbar open={notice.open} autoHideDuration={4200} onClose={() => setNotice((value) => ({ ...value, open: false }))} anchorOrigin={{ vertical: "bottom", horizontal: "center" }}>
        <Alert severity={notice.severity} variant="filled" sx={{ borderRadius: 2 }}>{notice.message}</Alert>
      </Snackbar>
    </Box>
  );
};

export default ResetPassword;
