# 📱 AskFix.In - APK Build Instructions

## Prerequisites

1. **Expo Account** (Free)
   - Sign up at: https://expo.dev/signup

2. **Node.js & Yarn**
   - Already installed in your project

3. **Git & GitHub**
   - For exporting code from Emergent

---

## Step 1: Export Code from Emergent ⬇️

1. Go to your Emergent dashboard
2. Click **"Save to GitHub"** or **"Push to GitHub"**
3. This will create a GitHub repository with your code
4. Copy the repository URL

---

## Step 2: Clone and Setup Locally 💻

```bash
# Clone your repository
git clone <your-github-repo-url>
cd askfix-in

# Navigate to frontend
cd frontend

# Install dependencies
yarn install
```

---

## Step 3: Install EAS CLI 🛠️

```bash
# Install globally
npm install -g eas-cli

# Verify installation
eas --version
```

---

## Step 4: Login to Expo 🔐

```bash
# Login (will open browser)
eas login

# Enter your Expo credentials
```

---

## Step 5: Configure EAS Project 🎯

```bash
# Initialize EAS in your project
eas build:configure

# This will:
# - Create eas.json (already created)
# - Update app.json (already configured)
# - Generate a project ID
```

---

## Step 6: Build APK 🏗️

### For Testing (Recommended First):

```bash
# Build preview APK
eas build --platform android --profile preview
```

### For Production:

```bash
# Build production APK
eas build --platform android --profile production
```

### What Happens:
1. EAS uploads your code to Expo servers
2. Builds APK in the cloud (takes 10-20 minutes)
3. Provides download link when complete
4. You'll get email notification with link

---

## Step 7: Download APK 📥

**Option A:** Check your email for build completion notification with download link

**Option B:** Check Expo dashboard:
```bash
# View builds
eas build:list

# Or visit: https://expo.dev/accounts/[your-account]/projects/askfix-in/builds
```

**Option C:** CLI will show download URL when build completes

---

## Step 8: Install APK on Android 📲

1. **Download APK** to your Android phone
2. **Enable "Install from Unknown Sources"**:
   - Settings → Security → Unknown Sources (enable)
3. **Open APK file** and install
4. **Launch AskFix.In app**

---

## Building for Google Play Store (AAB) 🏪

For Play Store submission, you need AAB (not APK):

```bash
# Build AAB for Play Store
eas build --platform android --profile production

# Note: Production profile creates AAB by default for Play Store
```

To force AAB format, update `eas.json`:
```json
{
  "build": {
    "production": {
      "android": {
        "buildType": "app-bundle"
      }
    }
  }
}
```

---

## Quick Reference 📋

### Useful Commands:

```bash
# Check build status
eas build:list

# View specific build
eas build:view [build-id]

# Cancel build
eas build:cancel

# Check account info
eas whoami
```

---

## Troubleshooting 🔧

### Issue: "No Android credentials found"
**Solution:** EAS will automatically generate credentials on first build

### Issue: "Build failed"
**Solution:** Check build logs:
```bash
eas build:view [build-id]
```

### Issue: "Project ID not found"
**Solution:** Run:
```bash
eas build:configure
```

---

## App Information 📝

- **App Name:** AskFix.In
- **Package Name:** com.askfixin.app
- **Version:** 1.0.0
- **Version Code:** 1

---

## Testing Before Building ✅

 Before building APK, test locally:

```bash
# Start Expo development server
npx expo start

# Scan QR code with Expo Go app on your phone
# This lets you test without building
```

---

## Build Profiles Explained 📚

- **development**: For internal testing with dev tools
- **preview**: For testing before production (generates APK)
- **production**: For Play Store or production APK

---

## Cost 💰

- **EAS Build:** Free tier includes limited builds per month
- **Unlimited Builds:** Requires Expo paid plan
- **First build:** Always free

---

## Next Steps After APK ➡️

1. **Test APK** on multiple Android devices
2. **Fix any bugs** found during testing
3. **Prepare Play Store assets**:
   - Screenshots (at least 2)
   - App description
   - Privacy policy
   - Feature graphic
4. **Create Play Store account** ($25 one-time)
5. **Submit to Play Store**

---

## Support 🆘

- **Expo Documentation:** https://docs.expo.dev/build/introduction/
- **EAS Build Guide:** https://docs.expo.dev/build/setup/
- **Expo Forums:** https://forums.expo.dev/
- **Emergent Support:** Contact via dashboard

---

## Quick Start Summary 🚀

```bash
# 1. Export from Emergent → GitHub
# 2. Clone locally
git clone <repo-url> && cd askfix-in/frontend

# 3. Install dependencies
yarn install

# 4. Install and login to EAS
npm install -g eas-cli && eas login

# 5. Configure project
eas build:configure

# 6. Build APK
eas build --platform android --profile preview

# 7. Download from link in email/terminal
# 8. Install on Android phone
```

---

**🎉 You're all set! Your app is ready to be built into an APK.**
