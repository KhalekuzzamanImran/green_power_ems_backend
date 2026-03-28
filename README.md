# Green Power EMS Backend + Portal

## Backend

Run the Django backend:

```bash
python manage.py migrate
python manage.py runserver
```

## Frontend

The React portal lives in the root-level [`frontend/`](/home/imrankhan/Desktop/green_power_ems_backend/frontend) directory and talks to the backend through Vite proxy routes.

Install and run it:

```bash
cd frontend
npm install
npm run dev
```

Build it for Django to serve directly:

```bash
cd frontend
npm run build
```

Frontend routes cover:

- registration
- email verification request and confirmation
- login and token refresh
- password reset request and confirmation
- profile update
- password change
- logout and logout-all
- backend health check
- Swagger / ReDoc / OpenAPI links

Use [`frontend/.env.example`](/home/imrankhan/Desktop/green_power_ems_backend/frontend/.env.example) as the reference for frontend environment variables.

## Django Serving The Built Frontend

Once the frontend is built, Django serves the generated app directly from [`frontend/dist/`](/home/imrankhan/Desktop/green_power_ems_backend/frontend/dist).

- Non-API routes render the React app shell
- API routes remain under `/api/`
- Admin remains under `/admin/`
- Frontend assets are served from `/static/`

If you change the React app, rebuild it before testing through Django:

```bash
cd frontend
npm run build
cd ..
python manage.py runserver
```
