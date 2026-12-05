require('dotenv').config();
const bcrypt = require('bcryptjs');
const mongoose = require('mongoose');
const User = require('../models/user');

const ADMIN_EMAIL = 'krushilmodi1234@gmail.com';

function promptHidden(label) {
  return new Promise((resolve, reject) => {
    if (!process.stdin.isTTY) {
      return reject(new Error('Run this script directly inside an interactive local terminal.'));
    }
    process.stdout.write(label);
    const stdin = process.stdin;
    const wasRaw = Boolean(stdin.isRaw);
    stdin.setRawMode(true);
    stdin.resume();
    stdin.setEncoding('utf8');

    let value = '';
    const onData = (ch) => {
      if (ch === '\r' || ch === '\n' || ch === '\u0004') {
        stdin.setRawMode(wasRaw);
        stdin.pause();
        stdin.removeListener('data', onData);
        process.stdout.write('\n');
        resolve(value);
      } else if (ch === '\u0003') {
        stdin.setRawMode(wasRaw);
        stdin.pause();
        stdin.removeListener('data', onData);
        process.stdout.write('\nCancelled.\n');
        process.exit(1);
      } else if (ch === '\u0008' || ch === '\x7f') {
        if (value.length > 0) value = value.slice(0, -1);
      } else {
        value += ch;
      }
    };
    stdin.on('data', onData);
  });
}

async function main() {
  const uri = process.env.MONGO_URI;
  if (!uri) {
    console.error('Missing MONGO_URI environment variable (set locally or in untracked backend/.env).');
    process.exit(1);
  }

  const pw1 = await promptHidden(`Enter new password for admin (${ADMIN_EMAIL}) [hidden]: `);
  if (pw1.length < 6) {
    console.error('Password must be at least 6 characters (per User schema minlength: 6).');
    process.exit(1);
  }
  const pw2 = await promptHidden('Confirm new password [hidden]: ');
  if (pw1 !== pw2) {
    console.error('Passwords do not match. No changes applied.');
    process.exit(1);
  }

  await mongoose.connect(uri);
  try {
    const admin = await User.findOne({ email: ADMIN_EMAIL, role: 'admin' });
    if (!admin) {
      console.error(`Admin account ${ADMIN_EMAIL} (role: 'admin') was not found. No users modified.`);
      process.exit(1);
    }

    const salt = await bcrypt.genSalt(10);
    const hash = await bcrypt.hash(pw1, salt);
    await User.updateOne({ _id: admin._id, role: 'admin' }, { $set: { password: hash } });

    const reloaded = await User.findById(admin._id);
    const verified = await reloaded.matchPassword(pw1);
    if (!verified) {
      console.error('Verification failed after update.');
      process.exit(1);
    }
    console.log(`Admin password hash updated and verified cleanly for ${ADMIN_EMAIL}. Other records untouched.`);
  } finally {
    await mongoose.disconnect();
  }
}

main().catch((err) => {
  console.error('Reset failed:', err.message);
  process.exit(1);
});
