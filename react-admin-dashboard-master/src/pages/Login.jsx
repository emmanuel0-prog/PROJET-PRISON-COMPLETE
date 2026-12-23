import React, { useState } from "react";
import api from "../api";
import {
  Alert,
  Box,
  Button,
  Checkbox,
  CircularProgress,
  Divider,
  FormControlLabel,
  InputAdornment,
  Paper,
  Snackbar,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { ArrowBackRounded, LockOutlined, PersonOutline, VpnKeyOutlined, SecurityOutlined } from "@mui/icons-material";
import sceauRdc from "../assets/gouvernement rdc.png";
import drapeauRdc from "../assets/rdc.png";

const Login = () => {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [credentials, setCredentials] = useState({ username: "", password: "", otp: "" });
  const [remember, setRemember] = useState(true);
  const [notice, setNotice] = useState({ open: false, message: "", severity: "success" });

  const notify = (message, severity = "success") => setNotice({ open: true, message, severity });

  const handleLogin = async () => {
    if (loading) return;
    if (step === 1 && (!credentials.username || !credentials.password)) {
      notify("Saisissez votre identifiant et votre mot de passe.", "warning");
      return;
    }
    if (step === 2 && credentials.otp.length !== 6) {
      notify("Saisissez les six chiffres du code de vérification.", "warning");
      return;
    }

    setLoading(true);
    try {
      const payload = { username: credentials.username, password: credentials.password };
      if (step === 2) payload.otp = credentials.otp.trim();
      const { data } = await api.post("login/", payload);

      if (data.step === "2FA_REQUIRED" || (data.requires_otp && step === 1)) {
        setStep(2);
        notify("Un code de vérification est requis.", "info");
        return;
      }

      if (data.access) {
        localStorage.setItem("access", data.access);
        localStorage.setItem("refresh", data.refresh);
        if (data.user) localStorage.setItem("user", JSON.stringify(data.user));
        notify("Connexion sécurisée réussie.");
        window.setTimeout(() => { window.location.href = "/"; }, 650);
      }
    } catch (error) {
      notify(
        error.response?.data?.error ||
        error.response?.data?.detail ||
        "Identifiant ou mot de passe incorrect.",
        "error",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "#F3F6FA", display: "grid", placeItems: "center", p: { xs: 2, md: 4 } }}>
      <Paper
        elevation={0}
        sx={{
          width: "min(1040px, 100%)",
          minHeight: { xs: "auto", md: 650 },
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "46% 54%" },
          borderRadius: "18px",
          overflow: "hidden",
          border: "1px solid #DDE6EF",
          boxShadow: "0 24px 70px rgba(21,38,60,.14)",
        }}
      >
        <Box
          sx={{
            position: "relative",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            p: { xs: 3, md: 5 },
            color: "#FFFFFF",
            background: "linear-gradient(145deg, #00284D 0%, #003366 58%, #0055A4 100%)",
            overflow: "hidden",
            "&::after": {
              content: '""',
              position: "absolute",
              width: 380,
              height: 380,
              borderRadius: "50%",
              right: -230,
              bottom: -230,
              border: "55px solid rgba(247,209,23,.10)",
            },
          }}
        >
          <Stack direction="row" alignItems="center" justifyContent="space-between" position="relative" zIndex={1}>
            <Box component="img" src={sceauRdc} alt="Sceau RDC" sx={{ width: 72, height: 72, borderRadius: "50%", bgcolor: "#FFFFFF", p: 0.6 }} />
            <Box component="img" src={drapeauRdc} alt="Drapeau RDC" sx={{ width: 52, height: 36, objectFit: "cover", borderRadius: "5px", boxShadow: "0 5px 15px rgba(0,0,0,.22)" }} />
          </Stack>

          <Box position="relative" zIndex={1} maxWidth={390} mt={{ xs: 6, md: 0 }}>
            <Box sx={{ width: 44, height: 4, bgcolor: "#D4AF37", borderRadius: 2, mb: 2.5 }} />
            <Typography sx={{ fontSize: { xs: 28, md: 38 }, lineHeight: 1.12, fontWeight: 850, letterSpacing: "-.035em" }}>
              Application nationale de gestion pénitentiaire
            </Typography>
            <Typography sx={{ mt: 2, color: "rgba(255,255,255,.78)", lineHeight: 1.7, fontSize: 14 }}>
              Ministère de la Justice et Garde des Sceaux · République démocratique du Congo
            </Typography>
          </Box>

          <Stack direction="row" spacing={1} alignItems="center" position="relative" zIndex={1} sx={{ mt: 5 }}>
            <SecurityOutlined sx={{ color: "#F7D117", fontSize: 18 }} />
            <Typography sx={{ fontSize: 12, color: "rgba(255,255,255,.82)", fontWeight: 700, letterSpacing: ".02em" }}>
              ACCÈS PROTÉGÉ · SYSTÈME D’AUDIT ACTIF
            </Typography>
          </Stack>
        </Box>

        <Box sx={{ p: { xs: 3, sm: 5, md: 6 }, display: "flex", alignItems: "center" }}>
          <Box width="100%">
            {step === 2 && (
              <Button
                startIcon={<ArrowBackRounded />}
                onClick={() => { setStep(1); setCredentials((value) => ({ ...value, otp: "" })); }}
                sx={{ mb: 2, px: 0, color: "text.secondary" }}
              >
                Retour
              </Button>
            )}
            <Typography variant="overline" sx={{ color: "primary.main", fontWeight: 850, letterSpacing: ".12em" }}>
              {step === 1 ? "Portail sécurisé" : "Double authentification"}
            </Typography>
            <Typography variant="h4" sx={{ mt: 0.5, mb: 1, fontWeight: 850, letterSpacing: "-.025em" }}>
              {step === 1 ? "Bienvenue" : "Vérification requise"}
            </Typography>
            <Typography color="text.secondary" sx={{ mb: 4, lineHeight: 1.6 }}>
              {step === 1
                ? "Identifiez-vous pour accéder à votre espace professionnel."
                : "Entrez le code à six chiffres généré par votre application."}
            </Typography>

            {step === 1 ? (
              <Stack spacing={2.25}>
                <TextField
                  label="Identifiant"
                  name="username"
                  value={credentials.username}
                  onChange={(event) => setCredentials((value) => ({ ...value, username: event.target.value }))}
                  onKeyDown={(event) => event.key === "Enter" && handleLogin()}
                  fullWidth
                  InputProps={{
                    startAdornment: <InputAdornment position="start"><PersonOutline sx={{ color: "text.secondary", fontSize: 20 }} /></InputAdornment>,
                  }}
                />
                <TextField
                  label="Mot de passe"
                  name="password"
                  type="password"
                  value={credentials.password}
                  onChange={(event) => setCredentials((value) => ({ ...value, password: event.target.value }))}
                  onKeyDown={(event) => event.key === "Enter" && handleLogin()}
                  fullWidth
                  InputProps={{
                    startAdornment: <InputAdornment position="start"><LockOutlined sx={{ color: "text.secondary", fontSize: 20 }} /></InputAdornment>,
                  }}
                />
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <FormControlLabel
                    control={<Checkbox checked={remember} onChange={(event) => setRemember(event.target.checked)} size="small" />}
                    label={<Typography variant="body2">Se souvenir de moi</Typography>}
                  />
                  <Button href="/reset-password" size="small" sx={{ fontWeight: 800 }}>
                    Mot de passe oublié ?
                  </Button>
                </Stack>
              </Stack>
            ) : (
              <TextField
                label="Code de vérification"
                name="otp"
                value={credentials.otp}
                onChange={(event) => setCredentials((value) => ({ ...value, otp: event.target.value.replace(/\D/g, "").slice(0, 6) }))}
                onKeyDown={(event) => event.key === "Enter" && handleLogin()}
                fullWidth
                autoFocus
                inputProps={{ maxLength: 6, inputMode: "numeric", style: { textAlign: "center", letterSpacing: "0.55em", fontSize: 22, fontWeight: 850 } }}
                InputProps={{ startAdornment: <InputAdornment position="start"><VpnKeyOutlined sx={{ color: "text.secondary" }} /></InputAdornment> }}
              />
            )}

            <Button
              fullWidth
              size="large"
              onClick={handleLogin}
              disabled={loading}
              sx={{ mt: 3, height: 48, fontSize: 14 }}
            >
              {loading ? <CircularProgress size={22} color="inherit" /> : step === 1 ? "Se connecter" : "Confirmer le code"}
            </Button>

            <Divider sx={{ my: 3.5 }} />
            <Typography variant="caption" color="text.secondary" align="center" display="block">
              Ministère de la Justice · Direction des Services Pénitentiaires
            </Typography>
          </Box>
        </Box>
      </Paper>

      <Snackbar open={notice.open} autoHideDuration={4200} onClose={() => setNotice((value) => ({ ...value, open: false }))} anchorOrigin={{ vertical: "bottom", horizontal: "center" }}>
        <Alert severity={notice.severity} variant="filled" sx={{ borderRadius: 2, width: "100%" }}>
          {notice.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default Login;
