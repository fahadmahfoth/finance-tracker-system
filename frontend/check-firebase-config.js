#!/usr/bin/env node

const fs = require('fs');
const path = require('path');

const envPath = path.join(__dirname, '.env.local');

if (!fs.existsSync(envPath)) {
  console.error('❌ .env.local file not found!');
  console.log('📝 Creating .env.local from template...');
  const template = `# Firebase Configuration
# Get these values from Firebase Console -> Project Settings -> General -> Your apps -> Web app
NEXT_PUBLIC_FIREBASE_API_KEY=your_api_key_here
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your_project_id_here.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=your_project_id_here
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your_storage_bucket_here
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id_here
NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id_here

# API URL
NEXT_PUBLIC_API_URL=http://localhost:8000/api
`;
  fs.writeFileSync(envPath, template);
  console.log('✅ Created .env.local file');
  process.exit(1);
}

const envContent = fs.readFileSync(envPath, 'utf8');
const placeholderValues = ['your_api_key_here', 'your_sender_id_here', 'your_app_id_here'];

const requiredVars = {
  'NEXT_PUBLIC_FIREBASE_API_KEY': /NEXT_PUBLIC_FIREBASE_API_KEY=(.+)/,
  'NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID': /NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=(.+)/,
  'NEXT_PUBLIC_FIREBASE_APP_ID': /NEXT_PUBLIC_FIREBASE_APP_ID=(.+)/,
};

const missing = [];
const invalid = [];

Object.entries(requiredVars).forEach(([varName, regex]) => {
  const match = envContent.match(regex);
  if (!match || !match[1]) {
    missing.push(varName);
  } else {
    const value = match[1].trim();
    if (placeholderValues.includes(value)) {
      invalid.push(varName);
    }
  }
});

if (missing.length > 0 || invalid.length > 0) {
  console.error('❌ Firebase configuration is incomplete!');
  console.log('');
  if (missing.length > 0) {
    console.error('Missing variables:');
    missing.forEach(v => console.error(`  - ${v}`));
  }
  if (invalid.length > 0) {
    console.error('Invalid/placeholder values:');
    invalid.forEach(v => console.error(`  - ${v}`));
  }
  console.log('');
  console.log('📝 To fix this:');
  console.log('1. Go to: https://console.firebase.google.com/');
  console.log('2. Select your Firebase project');
  console.log('3. Go to: Project Settings → General → Your apps → Web app');
  console.log('4. Copy the Firebase configuration values');
  console.log('5. Update .env.local file with actual values');
  console.log('6. Restart dev server (npm run dev)');
  console.log('');
  console.log('📖 See FIREBASE_SETUP.md for detailed instructions');
  process.exit(1);
}

console.log('✅ Firebase configuration looks good!');
console.log('✅ All required variables are set');
process.exit(0);
