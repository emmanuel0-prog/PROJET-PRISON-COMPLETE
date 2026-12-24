const ROLE_HOME = {
  ADMIN: "/",
  MINISTRE: "/dashministre",
  INSPECTEUR: "/audit-logs",
  DIRECTEUR: "/",
  GREFFIER: "/detenus/liste",
  MEDECIN: "/dashboard-medecin",
  INTENDANT: "/stocks",
  AGENT: "/personnel/presence",
  SECURITE: "/carcerale/controle",
};

const ROLE_PATHS = {
  MINISTRE: ["/dashministre", "/dashia", "/rapport-ia-ministre", "/geographie", "/prisons", "/detenus/vigie"],
  INSPECTEUR: ["/audit-logs", "/auth-audit", "/rapport-ia-ministre", "/geographie", "/prisons", "/detenus/liste", "/documents-ecrou", "/detenus/vigie"],
  DIRECTEUR: [
    "/team", "/contacts", "/invoices", "/form", "/calendar", "/bar", "/pie", "/stream", "/line", "/faq",
    "/geography", "/biometrie", "/dossiers", "/personnel", "/visiteurs", "/carcerale", "/detenus",
    "/corbeille", "/intelligence", "/prisons", "/tribunaux", "/parquets", "/documents-ecrou", "/pavillons",
    "/cellules", "/managaffectations", "/mouvements-exterieurs-manage", "/centres-operations", "/stocks",
    "/preci", "/validation-deces", "/manage-deces", "/dashboard-medecin", "/detenus/vigie",
  ],
  GREFFIER: [
    "/detenus/liste",
    "/detenus/juridique",
    "/detenus/identification",
    "/detenus/alertes",
    "/detenus/vigie",
    "/dossiers",
    "/documents-ecrou",
    "/tribunaux",
    "/parquets",
  ],
  MEDECIN: ["/carcerale/medical", "/dashboard-medecin", "/deces", "/carcerale/deces", "/manage-deces"],
  INTENDANT: ["/stocks", "/carcerale/cantine", "/preci", "/centres-operations"],
  AGENT: ["/personnel/presence", "/personnel/kiosque", "/carcerale", "/detenus/liste", "/detenus/identification"],
  SECURITE: [
    "/carcerale/controle", "/carcerale/mouvement", "/intelligence", "/centres-operations",
    "/mouvements-exterieurs-manage", "/visiteurs", "/detenus/liste", "/detenus/identification",
  ],
};

const ROLE_FALLBACK_MENU = {
  ADMIN: [
    ["Tableau de bord", "/"],
    ["Vigie procédurale nationale", "/detenus/vigie"],
  ],
  MINISTRE: [
    ["Tableau de bord", "/dashministre"],
    ["Cartographie nationale", "/geographie"],
    ["Établissements", "/prisons"],
    ["Rapports stratégiques", "/rapport-ia-ministre"],
    ["Vigie procédurale nationale", "/detenus/vigie"],
  ],
  INSPECTEUR: [
    ["Journal d’audit", "/audit-logs"],
    ["Audit des authentifications", "/auth-audit"],
    ["Cartographie", "/geographie"],
    ["Vigie procédurale nationale", "/detenus/vigie"],
  ],
  DIRECTEUR: [
    ["Tableau de bord", "/"],
    ["Détenus", "/detenus/liste"],
    ["Personnel et présences", "/personnel/presence"],
    ["Échéances juridiques", "/detenus/alertes"],
    ["Vigie procédurale", "/detenus/vigie"],
    ["Établissement", "/prisons"],
  ],
  GREFFIER: [
    ["Détenus", "/detenus/liste"],
    ["Dossiers judiciaires", "/detenus/juridique"],
    ["Documents d’écrou", "/documents-ecrou"],
    ["Alertes d’échéance", "/detenus/alertes"],
    ["Vigie procédurale", "/detenus/vigie"],
    ["Tribunaux", "/tribunaux"],
    ["Parquets", "/parquets"],
  ],
  MEDECIN: [
    ["Tableau de bord médical", "/dashboard-medecin"],
    ["Suivi médical", "/carcerale/medical"],
    ["Registre des décès", "/deces"],
  ],
  INTENDANT: [
    ["Stocks", "/stocks"],
    ["Cantine", "/carcerale/cantine"],
    ["Rations alimentaires", "/preci"],
    ["Opérations journalières", "/centres-operations"],
  ],
  AGENT: [
    ["Présences du personnel", "/personnel/presence"],
    ["Kiosque personnel", "/personnel/kiosque"],
    ["Vie carcérale", "/carcerale"],
    ["Détenus", "/detenus/liste"],
  ],
  SECURITE: [
    ["Contrôle de sécurité", "/carcerale/controle"],
    ["Mouvements extérieurs", "/mouvements-exterieurs-manage"],
    ["Visiteurs", "/visiteurs"],
    ["Détenus", "/detenus/liste"],
  ],
};

export const getRoleHomePath = (role, isSuperuser = false) => {
  if (isSuperuser) return "/";
  return ROLE_HOME[String(role || "").toUpperCase()] || "/";
};

export const canAccessPath = (role, pathname, isSuperuser = false) => {
  if (isSuperuser || String(role || "").toUpperCase() === "ADMIN") return true;

  const path = `/${String(pathname || "").replace(/^\/+|\/+$/g, "")}`;
  if (path === "/") return true;

  const allowedPaths = ROLE_PATHS[String(role || "").toUpperCase()] || [];
  return allowedPaths.some((allowedPath) => path === allowedPath || path.startsWith(`${allowedPath}/`));
};

export const getRoleHomeTitle = (role) => ({
  MINISTRE: "Tableau de bord du Ministre",
  INSPECTEUR: "Journal d’audit",
  GREFFIER: "Dossiers judiciaires",
  MEDECIN: "Tableau de bord médical",
  INTENDANT: "Gestion des stocks",
  AGENT: "Présences du personnel",
  SECURITE: "Contrôle de sécurité",
}[String(role || "").toUpperCase()] || "Tableau de bord");

export const getRoleFallbackMenu = (role, isSuperuser = false) => {
  const normalizedRole = String(role || "").toUpperCase();
  const options = isSuperuser
    ? [["Tableau de bord", "/"], ["Vigie procédurale nationale", "/detenus/vigie"]]
    : ROLE_FALLBACK_MENU[normalizedRole] || [[getRoleHomeTitle(role), getRoleHomePath(role)]];
  return options.map(([title, path]) => ({ title, path, icon: "DashboardOutlined" }));
};
