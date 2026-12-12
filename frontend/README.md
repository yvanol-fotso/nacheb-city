# Frontend — SvelteKit (SPA statique)

```bash
cd frontend
cp .env.example .env     # VITE_API_URL=http://localhost:8000
npm install
npm run dev              # http://localhost:5173
npm run build            # génère build/ (site statique)
```

- `VITE_API_URL` est lu **au build**. Vide = même domaine que le site (nginx proxifie `/api`).
- Le build statique (`adapter-static`) se déploie tel quel sur Vercel, Netlify, Cloudflare Pages ou nginx. Définissez `VITE_API_URL` dans les variables d'environnement de l'hébergeur.
- Routes : `/` tableau de bord · `/buildings/[id]` · `/rooms/[id]` · `/tenants` · `/tenants/[id]` · `/privacy` · `/login`.
