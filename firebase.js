/**
 * Smart Starosta v9 — Firebase account gate with department-head report access.
 * 1 account = 1 private diary. Change firestore.rules if you later build shared groups.
 * Firebase web configuration is public; user privacy is enforced by Firestore Rules.
 */
import { initializeApp } from 'https://www.gstatic.com/firebasejs/13.2.0/firebase-app.js';
import { mountHeadDashboard } from './head-dashboard.js?v=9.5';
import { mountAiAssistant } from './ai-assistant.js?v=9.5';
import {
  getAuth, setPersistence, inMemoryPersistence, signInWithEmailAndPassword,
  createUserWithEmailAndPassword, sendPasswordResetEmail, signOut
} from 'https://www.gstatic.com/firebasejs/13.2.0/firebase-auth.js';
import {
  getFirestore, doc, getDoc, setDoc, onSnapshot, serverTimestamp, writeBatch, runTransaction
} from 'https://www.gstatic.com/firebasejs/13.2.0/firebase-firestore.js';

const firebaseConfig = {
  apiKey: 'AIzaSyAvGlVGjBkeP46X_3i5YmlXJScKQYxfrVU',
  authDomain: 'mykundelik.firebaseapp.com',
  projectId: 'mykundelik',
  storageBucket: 'mykundelik.firebasestorage.app',
  messagingSenderId: '557644602792',
  appId: '1:557644602792:web:601ad7e61c13bbe5bcd19d',
  measurementId: 'G-DXMZ5B34J2'
};

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);
const aiAssistant = mountAiAssistant({ app });

function friendlyError(error) {
  const code = error?.code || '';
  const messages = {
    'auth/invalid-email': 'Email дұрыс жазылмаған.',
    'auth/invalid-credential': 'Email немесе құпиясөз қате.',
    'auth/email-already-in-use': 'Бұл email бұрын тіркелген.',
    'auth/weak-password': 'Құпиясөз кемінде 6 таңбадан тұруы керек.',
    'auth/missing-password': 'Құпиясөзді енгіз.',
    'auth/too-many-requests': 'Өте көп әрекет жасалды. Кейін қайтала.',
    'auth/network-request-failed': 'Интернет байланысын тексер.',
    'auth/operation-not-allowed': 'Firebase Authentication ішінен Email/Password әдісін қос.',
    'permission-denied': 'Firestore Rules жарияланбаған немесе рұқсат бермейді.',
    'app/role-invalid': 'Бөлім меңгерушісі рөлі қате бапталған. Firebase staffRoles құжатын тексер.',
    'unavailable': 'Дерекқорға қосылу мүмкін болмады. Интернетті тексер.'
  };
  return messages[code] || `Қате: ${error?.message || 'Белгісіз қате'}`;
}


let stop, cleanup;
const privateDoc = uid => doc(db,'users',uid,'private','diary');
const reportDoc = uid => doc(db,'reports',uid);
// Older report rules allow only four fields. Keep all arrival times in the
// private diary even when those rules reject the extra report field.
async function compatibleReport(raw, write) {
  const data=JSON.parse(raw);
  try { await write(data); }
  catch(error) {
    if(error.code!=='permission-denied' || !('lateTimes' in data)) throw error;
    const {lateTimes,...legacy}=data;
    await write(legacy);
    return 'legacy';
  }
}
const actions = {
  async init(){
    await auth.authStateReady();
    await signOut(auth);
    await setPersistence(auth,inMemoryPersistence);
  },
  async login(mode,email,password){
    const method = mode === 'register' ? createUserWithEmailAndPassword : signInWithEmailAndPassword;
    const {user} = await method(auth,email,password);
    const role = await getDoc(doc(db,'staffRoles',user.uid));
    return {uid:user.uid,email:user.email,role:role.data() ?? null};
  },
  reset: email => sendPasswordResetEmail(auth,email),
  async read(uid){return (await getDoc(privateDoc(uid))).data()?.data},
  async save(uid,raw,projection){
    return compatibleReport(projection,data=>{
      const batch=writeBatch(db);
      batch.set(privateDoc(uid),{data:JSON.parse(raw),updatedAt:serverTimestamp()});
      batch.set(reportDoc(uid),{data,updatedAt:serverTimestamp()});
      return batch.commit();
    });
  },
  async head(role){
    aiAssistant.enableHead();
    cleanup=await mountHeadDashboard({db,user:auth.currentUser,role:JSON.parse(role),
      element:document.getElementById('head-dashboard'),setStatus:window.pyStatus,
      onAiSummary:items=>aiAssistant.updateHead(items)});
  },
  copy: uid=>navigator.clipboard.writeText(uid),
  async logout(){
    stop?.(); cleanup?.(); aiAssistant.reset();
    await signOut(auth);
  }
};
window.sdk = {
  async call(method,...args){
    try {return JSON.stringify({data:(await actions[method](...args)) ?? null})}
    catch(e){return JSON.stringify({error:friendlyError(e)})}
  },
  ensureReport(uid,raw){
    compatibleReport(raw,data=>runTransaction(db,async tx=>{
      const ref=reportDoc(uid);
      if(!(await tx.get(ref)).exists())tx.set(ref,{data,updatedAt:serverTimestamp()});
    })).catch(()=>{});
  },
  mount(uid,storageKey,online){
    window.SmartStarostaCloud={storageKey,queueSave:value=>window.pyQueue(JSON.stringify(value))};
    aiAssistant.enableStudent(()=>JSON.parse(localStorage.getItem(storageKey)||'{}'));
    window.dispatchEvent(new Event('smartstarosta:start'));
    if(online)stop=onSnapshot(privateDoc(uid),snap=>{
      const data=snap.data()?.data;
      if(data)window.pyRemote(JSON.stringify(data));
    },err=>window.pyStatus(friendlyError(err),'error'));
  },
  remote(raw){window.dispatchEvent(new CustomEvent('smartstarosta:remote',{detail:JSON.parse(raw)}))}
};
if ('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js',{updateViaCache:'none'}).catch(()=>{});


