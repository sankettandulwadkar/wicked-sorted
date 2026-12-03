# Wicked Sorted app

React + TypeScript, built with Vite, wrapped by Capacitor for iPhone and Android later.

## Try it on your phone (same Wi-Fi as your Mac)

1. Start the API in one terminal (see `backend/README.md`).
2. In a second terminal, install the app's packages (first time only):

   ```bash
   cd ~/workspaces/wicked-sorted/app && npm install
   ```

3. Start the app:

   ```bash
   cd ~/workspaces/wicked-sorted/app && npm run dev
   ```

4. On your phone, open the `Network:` address it prints (like `http://192.168.x.x:5173`).

## Checks

```bash
npm run lint && npm run typecheck && npm test
```
