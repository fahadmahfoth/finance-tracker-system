# Optional Google sign-in

1. Create your own Firebase project and add a web app.
2. Enable Google under Authentication → Sign-in method. Add your development host to the authorized domains if necessary.
3. Copy `.env.local.example` to `.env.local` in this directory. Fill in the `NEXT_PUBLIC_FIREBASE_*` fields from the web app configuration.
4. Create a service account key for the same project. Keep the JSON file outside the repository and set `GOOGLE_APPLICATION_CREDENTIALS` to its absolute path in the terminal running Django.
5. Restart Django and Next.js. Email and password sign-in is available independently of Firebase.
