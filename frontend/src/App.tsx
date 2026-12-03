import { useEffect, useState } from 'react'
import { BookOpen, Database, FileCheck2, Fingerprint, GitBranch, LayoutDashboard, ListChecks, LogOut, Menu, MessageSquareText, ShieldCheck, Users } from 'lucide-react'

const API = import.meta.env.VITE_API_URL || `${window.location.protocol}//${window.location.hostname}:8000`
type User = { id:number; email:string; display_name:string; role:string }
type DataRow = Record<string, any>

async function call(path:string, options:RequestInit={}) {
  const headers = new Headers(options.headers || {})
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) headers.set('Content-Type','application/json')
  const response = await fetch(`${API}${path}`, { credentials:'include', ...options, headers })
  if (!response.ok) throw new Error((await response.json().catch(()=>({detail:'Request failed'}))).detail || `HTTP ${response.status}`)
  return response.status === 204 ? null : response.json()
}

export default function App() {
  const [user,setUser] = useState<User|null>(null)
  const [authReady,setAuthReady] = useState(false)
  const [section,setSection] = useState('Overview')
  const [data,setData] = useState<any>({})
  const [loadedSection,setLoadedSection] = useState<string|null>(null)
  const [error,setError] = useState('')
  const [loading,setLoading] = useState(false)
  const [refresh,setRefresh] = useState(0)
  const [mobileOpen,setMobileOpen] = useState(false)

  useEffect(() => {
    const refreshWorkspace = () => setRefresh((value) => value + 1)
    window.addEventListener('privacyops-refresh', refreshWorkspace)
    return () => window.removeEventListener('privacyops-refresh', refreshWorkspace)
  }, [])

  useEffect(() => {
    let active = true
    call('/api/auth/me')
      .then((currentUser) => {
        if (active) setUser(currentUser)
      })
      .catch(() => {
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setAuthReady(true)
      })

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!user) return

    let active = true
    const endpoints: Record<string, string> = {
      Overview: '/api/dashboard',
      Inventory: '/api/activities',
      Systems: '/api/systems',
      Consent: '/api/consent-events',
      Notices: '/api/notices',
      'Rights requests': '/api/rights-requests',
      Assessments: '/api/assessments',
      Rules: '/api/rules',
      'Audit history': '/api/audit-events',
    }

    setLoading(true)
    setError('')
    if (section === 'Document review') {
      setData(null)
      setLoadedSection(section)
      setLoading(false)
    } else if (section === 'Privacy risk') {
      Promise.all([call('/api/activities'), call('/api/risks/assessments'), call('/api/risks/methodology')])
        .then(([activities, assessments, methodology]) => {
          if (active) { setData({ activities, assessments, methodology }); setLoadedSection(section) }
        })
        .catch((requestError: Error) => { if (active) { setError(requestError.message); setData({ activities: [], assessments: [] }); setLoadedSection(section) } })
        .finally(() => { if (active) setLoading(false) })
    } else if (section === 'Data flows') {
      const canManageFlows = ['administrator', 'privacy_officer', 'records_officer'].includes(user.role)
      Promise.all(canManageFlows
        ? [call('/api/data-flows'), call('/api/systems'), call('/api/activities')]
        : [call('/api/data-flows'), Promise.resolve([]), Promise.resolve([])])
        .then(([flows, systems, activities]) => {
          if (active) { setData({ flows, systems, activities }); setLoadedSection(section) }
        })
        .catch((requestError: Error) => { if (active) { setError(requestError.message); setData({ flows: [], systems: [], activities: [] }); setLoadedSection(section) } })
        .finally(() => { if (active) setLoading(false) })
    } else if (section === 'Remediation') {
      Promise.all([call('/api/remediation/tasks'), call('/api/assessments')])
        .then(([tasks, assessments]) => {
          if (active) { setData({ tasks, assessments }); setLoadedSection(section) }
        })
        .catch((requestError: Error) => { if (active) { setError(requestError.message); setData({ tasks: [], assessments: [] }) ; setLoadedSection(section) } })
        .finally(() => { if (active) setLoading(false) })
    } else {
      call(endpoints[section] || endpoints.Overview)
        .then((result) => {
          if (active) {
            setData(result)
            setLoadedSection(section)
          }
        })
        .catch((requestError: Error) => {
          if (active) {
            setError(requestError.message)
            setData(section === 'Overview' || section === 'Rules' ? {} : [])
            setLoadedSection(section)
          }
        })
        .finally(() => {
          if (active) setLoading(false)
        })
    }

    return () => {
      active = false
    }
  }, [section, user, refresh])

  async function login(e:React.FormEvent<HTMLFormElement>){e.preventDefault();setError('');const f=new FormData(e.currentTarget);try{setUser(await call('/api/auth/login',{method:'POST',body:JSON.stringify({email:f.get('email'),password:f.get('password')})}))}catch(e:any){setError(e.message)}}
  async function logout(){await call('/api/auth/logout',{method:'POST'}).catch(()=>{});setUser(null);setSection('Overview');setData({});setLoadedSection(null)}
  async function addActivity(e:React.FormEvent<HTMLFormElement>){e.preventDefault();const f=new FormData(e.currentTarget);const list=(key:string)=>String(f.get(key)||'').split(',').map(s=>s.trim()).filter(Boolean);try{await call('/api/activities',{method:'POST',body:JSON.stringify({name:f.get('name'),system_id:f.get('system_id')?Number(f.get('system_id')):null,purpose:f.get('purpose'),owner:f.get('owner'),asserted_ground:f.get('ground'),applicability_decision:f.get('applicability_decision'),applicability_note:f.get('applicability_note'),data_categories:list('categories'),data_subject_groups:list('subjects'),collection_sources:list('sources'),recipients:list('recipients'),transfer_locations:list('locations'),retention_days:f.get('retention_days')?Number(f.get('retention_days')):null,retention_trigger:f.get('retention_trigger'),deletion_method:f.get('deletion_method'),includes_children_data:f.get('children')==='on',review_date:f.get('review_date')||null,evidence:list('evidence')})});setSection('Inventory');setRefresh(x=>x+1)}catch(e:any){setError(e.message)}}
  async function createRecord(path:string,body:Record<string,unknown>,sectionName:string){try{await call(path,{method:'POST',body:JSON.stringify(body)});setSection(sectionName);setRefresh(x=>x+1)}catch(e:any){setError(e.message)}}
  async function runAssessment(activity_id:number){try{await call('/api/assessments',{method:'POST',body:JSON.stringify({activity_id})});setSection('Assessments')}catch(e:any){setError(e.message)}}
  async function updateRequest(id:number,body:Record<string,unknown>){try{await call(`/api/rights-requests/${id}`,{method:'PATCH',body:JSON.stringify(body)});setSection('Rights requests');setRefresh(x=>x+1)}catch(e:any){setError(e.message)}}

  if (!authReady) {
    return <div className="login-shell"><p className="muted">Checking workspace access…</p></div>
  }

  if (!user) {
    return (
      <div className="login-shell">
        <div className="login-card">
          <div className="brand">
            <span className="brand-mark"><ShieldCheck size={21} /></span>
            <span>PrivacyOps <b>Edu</b></span>
          </div>
          <p className="eyebrow">PRIVACY OPERATIONS</p>
          <h1>Sign in to your workspace</h1>
          <p className="muted">Use the account created for this workspace.</p>
          <form onSubmit={login}>
            <label>
              Email
              <input name="email" type="email" required placeholder="name@institution.edu" />
            </label>
            <label>
              Password
              <input name="password" type="password" required />
            </label>
            <button className="primary wide">Sign in</button>
          </form>
          {error && <p className="error" role="alert">{error}</p>}
          <p className="login-note">Need access? Contact your workspace administrator.</p>
        </div>
      </div>
    )
  }

  const nav=[['Overview',LayoutDashboard],['Inventory',Database],['Systems',Fingerprint],['Data flows',GitBranch],['Consent',Users],['Notices',BookOpen],['Rights requests',MessageSquareText],['Document review',FileCheck2],['Privacy risk',ShieldCheck],['Remediation',ListChecks],['Assessments',FileCheck2],['Rules',ShieldCheck],['Audit history',ShieldCheck]] as const
  const visibleNav=nav.filter(([name])=>user.role==='data_principal'?['Overview','Notices','Rights requests'].includes(name):user.role==='records_officer'? !['Privacy risk','Assessments','Rules','Audit history'].includes(name):user.role==='reviewer'? !['Systems','Consent','Notices'].includes(name):true)
  const canCreateActivities = ['administrator', 'privacy_officer', 'records_officer'].includes(user.role)
  const pageDescriptions: Record<string, string> = {
    Overview: 'A working view of systems, processing, requests, and saved reviews.',
    Inventory: 'Record what data is used, why it is used, and where evidence is kept.',
    Systems: 'Keep the applications and services in scope easy to identify.',
    'Data flows': 'Map directed transfers between registered systems and show the data and safeguards involved.',
    Consent: 'Review grant and withdrawal events without overwriting history.',
    Notices: 'Keep each notice version linked to its purpose.',
    'Rights requests': 'Track requests, ownership, verification, and next steps.',
    'Document review': 'Extract candidate evidence from synthetic policy text.',
    'Privacy risk': 'Score and compare inventory risk with an explainable, versioned method.',
    Remediation: 'Assign, evidence, review, and close remediation work with an auditable history.',
    Assessments: 'Review saved outcomes alongside their ruleset and source evidence.',
    Rules: 'Inspect the scoped readiness checks and their source material.',
    'Audit history': 'Review recent changes made in this workspace.',
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
        <div className="brand">
          <span className="brand-mark"><ShieldCheck size={21} /></span>
          <span>PrivacyOps <b>Edu</b></span>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav>
          {visibleNav.map(([name, Icon]) => (
            <button
              key={name}
              className={section === name ? 'nav-item active' : 'nav-item'}
              onClick={() => {
                setSection(name)
                setMobileOpen(false)
              }}
            >
              <Icon size={17} />
              {name}
            </button>
          ))}
        </nav>
        <div className="side-bottom">
          <div className="user-chip">
            <div className="avatar">{user.display_name[0]}</div>
            <div>
              <strong>{user.display_name}</strong>
              <small>{user.role.replaceAll('_', ' ')}</small>
            </div>
          </div>
          <button className="logout" onClick={logout}>
            <LogOut size={16} /> Sign out
          </button>
        </div>
      </aside>
      <main className="main">
        <header>
          <button
            className="mobile-menu"
            aria-label="Open navigation"
            aria-expanded={mobileOpen}
            onClick={() => setMobileOpen((open) => !open)}
          >
            <Menu size={18} />
          </button>
          <div className="breadcrumb">Workspace <span>/</span> <b>{section}</b></div>
          <div className="header-right">
            <span className="live-dot" /> Workspace connected
            <div className="avatar small">{user.display_name[0]}</div>
          </div>
        </header>
        <div className="page">
          <div className="page-heading">
            <div>
              <p className="eyebrow">PRIVACY OPERATIONS</p>
              <h1>{section}</h1>
              <p className="muted">{pageDescriptions[section]}</p>
            </div>
            {section === 'Inventory' && canCreateActivities && (
              <button
                className="primary"
                onClick={() => document.getElementById('add-activity')?.scrollIntoView({ behavior: 'smooth' })}
              >
                + Add activity
              </button>
            )}
          </div>
          {error && <div className="alert error" role="alert">{error}</div>}
          {loading || loadedSection !== section ? (
            <div className="loading">Loading workspace…</div>
          ) : (
            <Content
              section={section}
              data={data}
              onAssess={runAssessment}
              onAddActivity={addActivity}
              onSave={(path, body, name) => createRecord(path, body, name)}
              onUpdateRequest={updateRequest}
              onNavigate={setSection}
              canCreateActivities={canCreateActivities}
              role={user.role}
            />
          )}
          <footer>
            PrivacyOps Edu <span>•</span> Readiness support only; not legal advice, certification, or a guarantee of compliance.
          </footer>
        </div>
      </main>
    </div>
  )
}

function Content({section,data,onAssess,onAddActivity,onSave,onUpdateRequest,onNavigate,canCreateActivities,role}:{section:string;data:any;onAssess:(id:number)=>void;onAddActivity:(e:React.FormEvent<HTMLFormElement>)=>void;onSave:(path:string,body:Record<string,unknown>,section:string)=>void;onUpdateRequest:(id:number,body:Record<string,unknown>)=>void;onNavigate:(section:string)=>void;canCreateActivities:boolean;role:string}){
 const allRiskTrend = [...(Array.isArray(data?.assessments) ? data.assessments : [])].reverse()
 const trendActivityId = allRiskTrend.at(-1)?.activity_id
 const riskTrend = allRiskTrend.filter((assessment:DataRow)=>assessment.activity_id===trendActivityId)
 if (section === 'Overview') {
   const stats = [
     ['Tracked systems', data.systems || 0, Fingerprint, 'Registered in the inventory'],
     ['Processing activities', data.activities || 0, Database, 'Mapped to a purpose'],
     ['Open rights requests', data.open_requests || 0, MessageSquareText, 'Awaiting resolution'],
     ['Saved assessments', data.assessments || 0, FileCheck2, 'Recorded for review'],
   ] as const
   const operationsStats = [
     ['Retention configured', data.activities_with_retention || 0, Database, 'Activities with a recorded period'],
     ['Active consents', data.consent?.ACTIVE || 0, Users, 'Latest event by subject and purpose'],
     ['Withdrawn consents', data.consent?.WITHDRAWN || 0, Users, 'Latest event by subject and purpose'],
     ['Pending document reviews', data.pending_reviews || 0, FileCheck2, 'Awaiting a reviewer decision'],
   ] as const
   const hasInventory = (data.systems || 0) + (data.activities || 0) > 0

   return (
     <>
       <div className="stat-grid">
         {stats.map(([label, value, Icon, detail]) => (
           <div className="stat-card" key={label}>
             <div className="stat-icon"><Icon size={18} /></div>
             <span>{label}</span>
             <strong>{value}</strong>
             <small>{detail}</small>
           </div>
         ))}
       </div>
       <div className="stat-grid secondary-stats">
         {operationsStats.map(([label, value, Icon, detail]) => (
           <div className="stat-card" key={label}>
             <div className="stat-icon"><Icon size={18} /></div>
             <span>{label}</span>
             <strong>{value}</strong>
             <small>{detail}</small>
           </div>
         ))}
       </div>
       <div className="panel-grid">
         <section className="panel">
           <div className="panel-title">
             <h2>{hasInventory ? 'Keep the processing map current' : 'Build the processing map'}</h2>
             <span className={`pill ${hasInventory ? '' : 'green'}`}>
               {hasInventory ? 'Inventory active' : 'First step'}
             </span>
           </div>
           <p>
             Record each system, purpose, data category, and retention point as they are confirmed.
             Use synthetic examples in this prototype.
           </p>
           <button className="text-button" onClick={() => onNavigate('Inventory')}>
             Open inventory →
           </button>
         </section>
         <section className="panel">
           <div className="panel-title">
             <h2>Assessment ruleset</h2>
             <span className="pill">{data.ruleset || 'Loading'}</span>
           </div>
           <p>Saved reviews retain the ruleset version and evidence references used at the time.</p>
           <div className="rule-summary">
             <ShieldCheck size={16} /> Scheduled dates remain future-effective until they start
           </div>
         </section>
       </div>
       <div className="panel-grid">
         <section className="panel">
           <div className="panel-title">
             <h2>Assessment findings</h2>
             <span className="pill">As of {data.assessment_date || '—'}</span>
           </div>
           <div className="finding-grid">
             {Object.entries(data.findings_by_outcome || {}).map(([outcome, count]) => (
               <div className="finding-count" key={outcome}>
                 <span>{outcome.replaceAll('_', ' ')}</span><b>{String(count)}</b>
               </div>
             ))}
           </div>
           <p className="muted">{data.findings_requiring_review || 0} findings require human review.</p>
         </section>
         <section className="panel">
           <div className="panel-title"><h2>Recent audit events</h2><span className="pill">Latest 5</span></div>
           {data.recent_audit_events?.length ? (
             <ul className="audit-preview">
               {data.recent_audit_events.map((event:DataRow, index:number) => (
                 <li key={`${event.action}-${event.object_type}-${event.object_id}-${index}`}>
                   <b>{event.action}</b><span>{event.object_type} {event.object_id && `#${event.object_id}`}</span>
                   <small>{event.actor} · {new Date(event.occurred_at).toLocaleString()}</small>
                 </li>
               ))}
             </ul>
           ) : <Empty title="No audit events yet" body="Recorded actions will appear here."/>}
         </section>
       </div>
       <section className="panel note-panel">
         <ShieldCheck size={18} />
         <div>
           <b>Review the evidence before acting</b>
           <p>
             An incomplete record is shown as insufficient evidence. Assessment outcomes support
             review; they do not decide legal applicability.
           </p>
         </div>
       </section>
     </>
   )
 }
 if (section === 'Inventory') {
   const canAssess = ['administrator', 'privacy_officer', 'reviewer'].includes(role)

   return (
     <>
       <div className="panel">
         <div className="panel-title">
           <h2>Processing activities</h2>
           <span className="pill">{data.length || 0} records</span>
         </div>
         {data.length ? (
           <div className="table-wrap">
             <table>
               <thead>
                 <tr>
                   <th>Activity</th>
                   <th>Purpose</th>
                   <th>System</th>
                   <th>Ground asserted</th>
                   <th>Owner</th>
                   {canAssess && <th>Review</th>}
                 </tr>
               </thead>
               <tbody>
                 {data.map((row: DataRow) => (
                   <tr key={row.id}>
                     <td>
                       <b>{row.name}</b>
                       <small>{(row.data_categories || []).join(', ') || 'No categories entered'}</small>
                     </td>
                     <td>{row.purpose}</td>
                     <td>{row.system?.name || '—'}</td>
                     <td><span className="pill">{row.asserted_ground}</span></td>
                     <td>{row.owner}</td>
                     {canAssess && (
                       <td>
                         <button className="text-button" onClick={() => onAssess(row.id)}>
                           Assess →
                         </button>
                       </td>
                     )}
                   </tr>
                 ))}
               </tbody>
             </table>
           </div>
         ) : (
           <Empty
             title="No activities yet"
             body="Add a synthetic processing activity to start an evidence-linked inventory."
           />
         )}
       </div>
       {canCreateActivities && (
         <form id="add-activity" className="panel form-panel" onSubmit={onAddActivity}>
           <h2>Add a processing activity</h2>
           <div className="form-grid">
             <label>Activity name<input name="name" required placeholder="e.g. Course registration" /></label>
             <label>System owner<input name="owner" placeholder="Registrar’s office" /></label>
             <label>System ID (optional)<input name="system_id" type="number" min="1" /></label>
             <label>Retention (days)<input name="retention_days" type="number" min="0" /></label>
             <label className="span-two">
               Purpose<textarea name="purpose" required placeholder="Describe the educational purpose" />
             </label>
             <label>Data categories<input name="categories" placeholder="student ID, course selections" /></label>
             <label>People represented<input name="subjects" placeholder="students, guardians, staff" /></label>
             <label>Collection sources<input name="sources" placeholder="admissions form, attendance system" /></label>
             <label>Recipients / processors<input name="recipients" placeholder="Campus SIS, processor name" /></label>
             <label>Transfer locations<input name="locations" placeholder="India, region if known" /></label>
             <label>Retention trigger<input name="retention_trigger" placeholder="Course completion, account closure" /></label>
             <label>Deletion method<input name="deletion_method" placeholder="Scheduled deletion, verified purge" /></label>
             <label>Review date<input name="review_date" type="date" /></label>
             <label>Evidence references<input name="evidence" placeholder="policy://retention-v1" /></label>
             <label className="check-label"><input name="children" type="checkbox" /> May include children’s data</label>
             <label>
               Asserted ground
               <select name="ground">
                 <option>UNASSESSED</option>
                 <option>CONSENT</option>
                 <option>CERTAIN_LEGITIMATE_USE</option>
                 <option>OTHER_REQUIRES_REVIEW</option>
               </select>
             </label>
             <label>
               Applicability decision
               <select name="applicability_decision">
                 <option>NOT_REVIEWED</option>
                 <option>IN_SCOPE</option>
                 <option>NOT_APPLICABLE</option>
               </select>
             </label>
             <label className="span-two">
               Applicability rationale (required when not applicable)
               <textarea name="applicability_note" maxLength={1000} />
             </label>
           </div>
           <button className="primary">Save activity</button>
         </form>
       )}
     </>
   )
 }
 if(section==='Systems')return <><div className="panel"><h2>Institutional systems</h2>{rows(data,[["id","ID"],["name","System"],["description","Description"],["owner","Owner"]])}</div><QuickForm title="Register an institutional system" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);onSave('/api/systems',{name:f.get('name'),description:f.get('description'),owner:f.get('owner')},'Systems')}}><label>System name<input name="name" required/></label><label>Owner<input name="owner" required/></label><label className="span-two">Description<textarea name="description"/></label></QuickForm></>
 if(section==='Consent')return <><div className="panel"><div className="panel-title"><h2>Consent event history</h2><span className="pill">Append-only events</span></div>{data?.length?data.map((event:DataRow)=><article className="consent-event" key={event.id}><div className="panel-title"><b>{event.subject_ref} · {event.purpose}</b><span className="pill">{event.event} · {event.propagation_status}</span></div><small>{new Date(event.occurred_at).toLocaleString()} · {event.notice_id?`Notice #${event.notice_id}`:'No notice linked'}</small>{event.propagations?.length>0&&<div className="propagation-list"><b>Downstream simulation targets</b>{event.propagations.map((target:DataRow)=><div className="propagation-row" key={target.id}><span>{target.target} · {target.status} · {target.attempts} attempts {target.note&&`· ${target.note}`}</span>{['administrator','privacy_officer','records_officer'].includes(role)&&target.status!=='SUCCEEDED'&&<div className="button-row"><button className="text-button" onClick={async()=>{await call(`/api/consent-propagations/${target.id}`,{method:'PATCH',body:JSON.stringify({status:'SUCCEEDED',note:'Synthetic delivery marked successful'})});onNavigate('Consent');window.dispatchEvent(new Event('privacyops-refresh'))}}>Mark delivered</button><button className="text-button" onClick={async()=>{const note=window.prompt('Enter a simulated failure reason');if(note){await call(`/api/consent-propagations/${target.id}`,{method:'PATCH',body:JSON.stringify({status:'FAILED',note})});window.dispatchEvent(new Event('privacyops-refresh'))}}}>Mark failed</button></div>}</div>)}</div>}</article>):<Empty title="No consent events yet" body="Record a synthetic grant or withdrawal to start the event history."/>}<p className="muted">Withdrawals create propagation targets from inventory recipients that share the recorded purpose. Delivery results are simulations only.</p></div><QuickForm title="Record a purpose-specific event" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);onSave('/api/consent-events',{subject_ref:f.get('subject_ref'),purpose:f.get('purpose'),event:f.get('event'),notice_id:f.get('notice_id')?Number(f.get('notice_id')):null},'Consent')}}><label>Synthetic subject<input name="subject_ref" required defaultValue="SYNTH-PRINCIPAL-002"/></label><label>Purpose<input name="purpose" required/></label><label>Event<select name="event"><option>GRANT</option><option>WITHDRAW</option></select></label><label>Notice ID (optional)<input name="notice_id" type="number" min="1"/></label></QuickForm></>
 if(section==='Notices')return <><div className="panel"><h2>Versioned privacy notices</h2>{rows(data,[["title","Notice"],["version","Version"],["purpose","Purpose"],["published_at","Published"]])}</div>{['administrator','privacy_officer'].includes(role)&&<QuickForm title="Publish a notice version" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);onSave('/api/notices',{title:f.get('title'),version:f.get('version'),purpose:f.get('purpose'),body:f.get('body')},'Notices')}}><label>Notice title<input name="title" required/></label><label>Version<input name="version" required placeholder="1.0"/></label><label>Purpose<input name="purpose" required/></label><label className="span-two">Notice text<textarea name="body" required/></label></QuickForm>}</>
 if(section==='Rights requests')return <RightsRequests data={data} role={role} onSave={onSave}/>
 if(section==='Document review')return <DocumentReview role={role}/>
 if(section==='Data flows')return <DataFlowMap data={data} role={role}/>
 if(section==='Remediation')return <RemediationWorkspace data={data} role={role}/>
 if(section==='Privacy risk')return <><div className="panel"><div className="panel-title"><h2>Transparent risk prioritization</h2><span className="pill amber">{data.methodology?.version || 'Project-defined heuristic'}</span></div><p>{data.methodology?.warning || 'Scores are project-defined prioritization aids, not scientific measurements or legal findings.'}</p><p>Weights: sensitivity 25%, affected people 20%, recipients 15%, retention 10%, access control 10%, security safeguards 10%, sharing 5%, incident history 5%. Missing inputs use cautious defaults and reduce confidence.</p></div><QuickForm title="Create a historical risk assessment" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);onSave('/api/risks/assessments',{activity_id:Number(f.get('activity_id')),affected_individuals:f.get('affected_individuals')?Number(f.get('affected_individuals')):null,access_control_maturity:f.get('access_control_maturity')===''?null:Number(f.get('access_control_maturity')),encrypted_at_rest:f.get('encrypted_at_rest')===''?null:f.get('encrypted_at_rest')==='true',sharing_arrangement_risk:f.get('sharing_arrangement_risk')===''?null:Number(f.get('sharing_arrangement_risk')),incident_history:f.get('incident_history')===''?null:Number(f.get('incident_history'))},'Privacy risk')}}><label>Processing activity<select name="activity_id" required defaultValue=""><option value="" disabled>Select an activity</option>{(data.activities||[]).map((a:DataRow)=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label><label>Estimated affected people<input name="affected_individuals" type="number" min="0" placeholder="Leave blank if unknown"/></label><label>Access control maturity (0–5)<select name="access_control_maturity" defaultValue=""><option value="">Unknown</option>{[0,1,2,3,4,5].map(n=><option key={n} value={n}>{n}</option>)}</select></label><label>Encryption at rest<select name="encrypted_at_rest" defaultValue=""><option value="">Unknown</option><option value="true">Yes</option><option value="false">No</option></select></label><label>Sharing arrangement risk (0–5)<select name="sharing_arrangement_risk" defaultValue=""><option value="">Unknown</option>{[0,1,2,3,4,5].map(n=><option key={n} value={n}>{n}</option>)}</select></label><label>Incident history (0–5)<select name="incident_history" defaultValue=""><option value="">Unknown</option>{[0,1,2,3,4,5].map(n=><option key={n} value={n}>{n}</option>)}</select></label></QuickForm><div className="panel">{riskTrend.length>1&&<figure aria-labelledby="risk-trend-title"><h2 id="risk-trend-title">Saved risk score trend for activity #{trendActivityId}</h2><svg viewBox="0 0 600 150" role="img" aria-label="Risk scores from oldest to newest, on a scale from zero to one hundred" style={{width:'100%',height:'auto',marginTop:12}}><line x1="40" y1="20" x2="40" y2="125" stroke="#cdd7cf"/><line x1="40" y1="125" x2="580" y2="125" stroke="#cdd7cf"/><text x="8" y="24" fontSize="11" fill="#59665e">100</text><text x="20" y="128" fontSize="11" fill="#59665e">0</text><polyline fill="none" stroke="#3c7b5d" strokeWidth="3" points={riskTrend.map((a:DataRow,i:number)=>`${40+(i*540/Math.max(1,riskTrend.length-1))},${125-(a.score*1.05)}`).join(' ')}/>{riskTrend.map((a:DataRow,i:number)=><circle key={a.id} cx={40+(i*540/Math.max(1,riskTrend.length-1))} cy={125-(a.score*1.05)} r="4" fill="#3c7b5d"><title>{`Assessment ${a.id}: ${a.score} of 100`}</title></circle>)}</svg><figcaption className="muted">Oldest to newest saved snapshots for one activity. A score change reflects recorded input or inventory changes and uses this project's heuristic.</figcaption></figure>}<h2>Assessment history</h2>{(data.assessments||[]).length?(data.assessments||[]).map((a:DataRow)=><article className="rule" key={a.id}><div className="rule-head"><b>Activity #{a.activity_id} · {a.category} risk · {a.score}/100</b><span className="pill">{a.confidence} confidence</span></div><p>{a.methodology_version} · {new Date(a.evaluated_at).toLocaleString()} · {a.evaluated_by}</p><div className="finding-grid">{a.factors.map((f:DataRow)=><div className="finding-count" key={f.factor}><span>{f.factor.replaceAll('_',' ')} · {f.contribution_points}/{f.weight_percent} pts</span><b>{f.rating_0_to_5}/5</b></div>)}</div><p>{(a.limitations||[]).join(' ')}</p></article>):<Empty title="No risk assessments yet" body="Choose an inventory activity and record the best available safeguard and impact estimates."/>}</div></>
 if(section==='Assessments')return <><div className="panel"><div className="panel-title"><h2>Assessment history</h2><span className="pill">Reproducible ruleset</span></div>{data.length?data.map((a:DataRow)=><div className="assessment" key={a.id}><div><b>Assessment #{a.id}</b><small>{a.ruleset_version} · {new Date(a.evaluated_at).toLocaleString()}</small></div><div className="result-list">{a.results.map((r:DataRow)=><span key={r.rule_id} className={`pill ${r.status==='PASS'?'green':r.status==='NOT_APPLICABLE'?'':'amber'}`}>{r.rule_id}: {r.status}</span>)}<button className="text-button" onClick={()=>{const blob=new Blob([JSON.stringify(a,null,2)],{type:'application/json'});const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download=`privacyops-assessment-${a.id}.json`;link.click();URL.revokeObjectURL(link.href)}}>Export report ↓</button></div></div>):<Empty title="No assessments saved" body="Create an inventory activity, then run an assessment from its row."/>}</div><div className="panel"><h2>Inventory report</h2><p>Download the current activity inventory as CSV.</p><a className="text-button" href={`${API}/api/reports/inventory.csv`} target="_blank" rel="noreferrer">Export inventory CSV ↓</a></div></>
 if(section==='Rules')return <div className="panel"><div className="panel-title"><div><h2>Deterministic rules registry</h2><p className="muted">Version: {data.ruleset_version}</p></div><span className="pill amber">Human review required</span></div>{(data.rules||[]).map((r:DataRow)=><article className="rule" key={r.id}><div className="rule-head"><b>{r.id} · {r.provision}</b><span className="pill">Effective {r.effective_from}</span></div><p>{r.description}</p><a href={r.source} target="_blank" rel="noreferrer">Official source ↗</a></article>)}<p className="disclaimer">{data.disclaimer}</p></div>
 if(section==='Audit history')return <div className="panel"><div className="panel-title"><h2>Security and workflow events</h2><span className="pill">Recent 200</span></div>{rows(data,[["occurred_at","Time"],["actor","Actor"],["action","Action"],["object_type","Object"],["object_id","Reference"]])}</div>
 return <Empty title="Coming soon" body="This workspace area is not available yet."/>
}

function RemediationWorkspace({data,role}:{data:any;role:string}){
 const canCreate=['administrator','privacy_officer'].includes(role)
 const canWork=['administrator','privacy_officer','records_officer'].includes(role)
 const canReview=['administrator','privacy_officer','reviewer'].includes(role)
 const [error,setError]=useState(''),[evidenceText,setEvidenceText]=useState<any>(null),[reviewComments,setReviewComments]=useState<Record<number,string>>({})
 async function refresh(){window.dispatchEvent(new Event('privacyops-refresh'))}
 async function createTask(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();setError('');const form=e.currentTarget;const f=new FormData(form)
  try{await call('/api/remediation/tasks',{method:'POST',body:JSON.stringify({title:f.get('title'),description:f.get('description'),assignee:f.get('assignee'),due_date:f.get('due_date')||null,priority:f.get('priority')})});form.reset();await refresh()}catch(err:any){setError(err.message)}
 }
 async function generateTasks(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();setError('');const f=new FormData(e.currentTarget);const assessmentId=f.get('assessment_id')
  try{const items=await call(`/api/remediation/tasks/from-assessment/${assessmentId}`,{method:'POST'});if(!items.length)setError('This assessment has no new POTENTIAL_GAP findings to generate tasks from.');else await refresh()}catch(err:any){setError(err.message)}
 }
 async function updateDetails(e:React.FormEvent<HTMLFormElement>,task:DataRow){
  e.preventDefault();setError('');const f=new FormData(e.currentTarget)
  try{await call(`/api/remediation/tasks/${task.id}/details`,{method:'PATCH',body:JSON.stringify({assignee:f.get('assignee'),due_date:f.get('due_date')||null,priority:f.get('priority'),comment:f.get('comment')})});await refresh()}catch(err:any){setError(err.message)}
 }
 async function changeStatus(task:DataRow,status:string){
  setError('');try{await call(`/api/remediation/tasks/${task.id}`,{method:'PATCH',body:JSON.stringify({status})});await refresh()}catch(err:any){setError(err.message)}
 }
 async function review(task:DataRow,decision:string,comment:string){
  if(!comment.trim()){setError('Enter a reviewer comment before deciding this task.');return}
  setError('');try{await call(`/api/remediation/tasks/${task.id}/review`,{method:'POST',body:JSON.stringify({decision,comment})});await refresh()}catch(err:any){setError(err.message)}
 }
 async function uploadEvidence(e:React.FormEvent<HTMLFormElement>,task:DataRow){
  e.preventDefault();setError('');const form=e.currentTarget;const file=new FormData(form).get('file')
  if(!(file instanceof File)||!file.size){setError('Choose a non-empty UTF-8 text, PDF, or DOCX file.');return}
  const body=new FormData();body.append('file',file)
  try{await call(`/api/remediation/tasks/${task.id}/evidence`,{method:'POST',body});form.reset();await refresh()}catch(err:any){setError(err.message)}
 }
 async function openEvidence(id:number){setError('');try{setEvidenceText(await call(`/api/remediation/evidence/${id}`))}catch(err:any){setError(err.message)}}
 const tasks=data?.tasks||[],assessments=data?.assessments||[]
 return <>
  {error&&<div className="alert error" role="alert">{error}</div>}
  <section className="panel"><div className="panel-title"><h2>Remediation work queue</h2><span className="pill">{tasks.length} tasks</span></div><p>Assessment-derived gaps can become tasks. Evidence is stored as extracted text with a SHA-256 digest; raw upload bytes are discarded.</p>
   {canCreate&&<form className="form-panel" onSubmit={generateTasks}><div className="form-grid"><label>Generate tasks from assessment<select name="assessment_id" required defaultValue=""><option value="" disabled>Select an assessment</option>{assessments.map((a:DataRow)=><option key={a.id} value={a.id}>Assessment #{a.id} · {a.ruleset_version}</option>)}</select></label><div className="form-actions"><button className="primary">Create tasks for potential gaps</button></div></div></form>}
   {tasks.length?tasks.map((task:DataRow)=><article className="request-card" key={task.id}><div className="panel-title"><div><h3>{task.title}</h3><small>Task #{task.id}{task.assessment_id?` · Assessment #${task.assessment_id} · ${task.rule_id}`:' · Manual task'} · Created {new Date(task.created_at).toLocaleString()}</small></div><span className={`pill ${['APPROVED','CLOSED'].includes(task.status)?'green':task.status==='PENDING_REVIEW'?'amber':''}`}>{task.status} · {task.priority}</span></div><p>{task.description}</p><p><b>Owner:</b> {task.assignee} · <b>Due:</b> {task.due_date||'Not set'} · <b>Evidence files:</b> {task.evidence_count}</p>{task.reviewer_comment&&<p><b>Reviewer:</b> {task.reviewer_comment}</p>}
    {task.evidence?.length>0&&<ul className="document-list">{task.evidence.map((ev:DataRow)=><li key={ev.id}><button className="text-button" onClick={()=>void openEvidence(ev.id)}>{ev.filename}</button><small>SHA-256 {ev.sha256} · uploaded by {ev.uploaded_by}</small></li>)}</ul>}
    {canWork&&<details><summary className="text-button">Assign or update priority and due date</summary><form className="form-grid action-form" onSubmit={e=>void updateDetails(e,task)}><label>Assignee<input name="assignee" defaultValue={task.assignee}/></label><label>Due date<input name="due_date" type="date" defaultValue={task.due_date||''}/></label><label>Priority<select name="priority" defaultValue={task.priority}>{['LOW','MEDIUM','HIGH','CRITICAL'].map(v=><option key={v}>{v}</option>)}</select></label><label>Comment<input name="comment" placeholder="Optional history note"/></label><button className="primary">Save assignment</button></form></details>}
    {canWork&&['ASSIGNED','REJECTED'].includes(task.status)&&<button className="text-button" onClick={()=>void changeStatus(task,'IN_PROGRESS')}>Start work</button>}
    {canWork&&task.status==='IN_PROGRESS'&&<><form className="button-row" onSubmit={e=>void uploadEvidence(e,task)}><label>Evidence file <input name="file" type="file" accept=".txt,.pdf,.docx" required/></label><button className="text-button">Upload evidence</button></form><button className="text-button" onClick={()=>void changeStatus(task,'PENDING_REVIEW')}>Submit for review</button></>}
    {canReview&&task.status==='PENDING_REVIEW'&&<div className="review-decision"><label>Reviewer comment<textarea value={reviewComments[task.id]||''} onChange={e=>setReviewComments({...reviewComments,[task.id]:e.target.value})} required maxLength={2000}/></label><div className="button-row"><button className="text-button" onClick={()=>void review(task,'APPROVE',reviewComments[task.id]||'')}>Approve evidence</button><button className="text-button" onClick={()=>void review(task,'REJECT',reviewComments[task.id]||'')}>Reject with comment</button></div></div>}
    {canWork&&task.status==='APPROVED'&&<button className="text-button" onClick={()=>void changeStatus(task,'CLOSED')}>Close approved task</button>}
    <details><summary className="text-button">View task history</summary><ol>{(task.history||[]).map((event:DataRow,index:number)=><li key={index}>{event.at} · {event.actor} · {event.action}{event.from_status&&` (${event.from_status} → ${event.to_status})`}{event.comment&&` · ${event.comment}`}</li>)}</ol></details>
   </article>):<Empty title="No remediation tasks" body="Create a task manually or generate one from an assessment potential gap."/>}
  </section>
  {canCreate&&<form className="panel form-panel" onSubmit={createTask}><h2>Create a remediation task</h2><div className="form-grid"><label>Task title<input name="title" required minLength={3}/></label><label>Assignee<input name="assignee" required defaultValue="Unassigned"/></label><label>Due date<input name="due_date" type="date"/></label><label>Priority<select name="priority" defaultValue="MEDIUM">{['LOW','MEDIUM','HIGH','CRITICAL'].map(v=><option key={v}>{v}</option>)}</select></label><label className="span-two">Description<textarea name="description"/></label></div><button className="primary">Create task</button></form>}
  {evidenceText&&<section className="panel"><div className="panel-title"><h2>{evidenceText.filename}</h2><button className="text-button" onClick={()=>setEvidenceText(null)}>Close</button></div><p>Uploaded by {evidenceText.uploaded_by} · SHA-256 {evidenceText.sha256}</p><pre className="extracted-text">{evidenceText.extracted_text}</pre></section>}
 </>
}

function DataFlowMap({data,role}:{data:any;role:string}){
 const canManage=['administrator','privacy_officer','records_officer'].includes(role)
 const [error,setError]=useState('')
 const systems=data?.systems||[], activities=data?.activities||[], flows=data?.flows||[]
 function payload(form:HTMLFormElement){
  const f=new FormData(form)
  return {source_system_id:Number(f.get('source_system_id')),destination_system_id:Number(f.get('destination_system_id')),activity_id:f.get('activity_id')?Number(f.get('activity_id')):null,data_categories:String(f.get('data_categories')||'').split(',').map(s=>s.trim()).filter(Boolean),purpose:f.get('purpose'),recipient:f.get('recipient'),safeguards:f.get('safeguards'),is_external:f.get('is_external')==='on'}
 }
 async function save(e:React.FormEvent<HTMLFormElement>,id?:number){
  e.preventDefault();setError('')
  try{await call(id?`/api/data-flows/${id}`:'/api/data-flows',{method:id?'PUT':'POST',body:JSON.stringify(payload(e.currentTarget))});window.dispatchEvent(new Event('privacyops-refresh'))}
  catch(err:any){setError(err.message)}
 }
 async function remove(id:number){
  if(!window.confirm('Remove this synthetic data-flow mapping?'))return
  try{await call(`/api/data-flows/${id}`,{method:'DELETE'});window.dispatchEvent(new Event('privacyops-refresh'))}
  catch(err:any){setError(err.message)}
 }
 const fields=(flow?:DataRow)=><><label>Source system<select name="source_system_id" required defaultValue={flow?.source_system_id||''}><option value="" disabled>Select source</option>{systems.map((s:DataRow)=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Destination system<select name="destination_system_id" required defaultValue={flow?.destination_system_id||''}><option value="" disabled>Select destination</option>{systems.map((s:DataRow)=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Linked activity (optional)<select name="activity_id" defaultValue={flow?.activity_id||''}><option value="">None</option>{activities.map((a:DataRow)=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label><label>Data categories (comma separated)<input name="data_categories" defaultValue={(flow?.data_categories||[]).join(', ')} placeholder="Contact details, attendance"/></label><label>Recipient<input name="recipient" defaultValue={flow?.recipient||''} placeholder="Department or synthetic service"/></label><label>Purpose<input name="purpose" defaultValue={flow?.purpose||''}/></label><label className="span-two">Safeguards<textarea name="safeguards" defaultValue={flow?.safeguards||''}/></label><label className="check-label"><input type="checkbox" name="is_external" defaultChecked={flow?.is_external||false}/> External recipient or service</label></>
 return <><section className="panel"><div className="panel-title"><h2>Directed system transfers</h2><span className="pill">{flows.length} mapped</span></div><p>Each arrow is a stored mapping linked to registered systems. External edges and incomplete descriptions are highlighted.</p>{error&&<p className="error" role="alert">{error}</p>}{flows.length?flows.map((flow:DataRow)=><article className={`flow-card ${flow.is_external?'flow-external':''}`} key={flow.id}><div className="flow-visual"><svg viewBox="0 0 600 96" role="img" aria-label={`${flow.source_system} sends data to ${flow.destination_system}`}><rect x="8" y="24" width="205" height="48" rx="8" fill="#eef5f0" stroke="#9ab8a2"/><text x="110" y="53" textAnchor="middle" fontSize="14" fill="#344239">{flow.source_system}</text><line x1="214" y1="48" x2="380" y2="48" stroke={flow.is_external?'#b67e27':'#558267'} strokeWidth="3"/><polygon points="380,48 367,41 367,55" fill={flow.is_external?'#b67e27':'#558267'}/><rect x="386" y="24" width="205" height="48" rx="8" fill={flow.is_external?'#fff8e9':'#eef5f0'} stroke={flow.is_external?'#d5af65':'#9ab8a2'}/><text x="488" y="53" textAnchor="middle" fontSize="14" fill="#344239">{flow.destination_system}</text></svg></div><div className="panel-title"><b>{flow.source_system} → {flow.destination_system}</b><span className={`pill ${flow.is_external?'amber':''}`}>{flow.is_external?'External sharing':'Internal transfer'}</span></div><p><b>Data:</b> {(flow.data_categories||[]).join(', ')||'Not recorded'} · <b>Purpose:</b> {flow.purpose||'Not recorded'} · <b>Recipient:</b> {flow.recipient||'Not recorded'}</p><p><b>Safeguards:</b> {flow.safeguards||'Not recorded'} {flow.activity_name&&<>· <b>Activity:</b> {flow.activity_name}</>}</p>{!flow.is_complete&&<p className="error" role="status">Incomplete mapping: {flow.missing_fields.join(', ')}</p>}{canManage&&<><details><summary className="text-button">Edit mapping</summary><form className="form-grid flow-edit" onSubmit={e=>void save(e,flow.id)}>{fields(flow)}<button className="primary">Save changes</button></form></details><button className="text-button" onClick={()=>void remove(flow.id)}>Delete mapping</button></>}</article>):<Empty title="No data flows mapped" body="Register source and destination systems, then record each synthetic transfer and its safeguards."/>}</section>{canManage&&<form className="panel form-panel" onSubmit={e=>void save(e)}><h2>Add a directed data flow</h2><div className="form-grid">{fields()}</div><button className="primary" disabled={systems.length<2}>Save mapping</button>{systems.length<2&&<p className="muted">Register at least two systems before mapping a transfer.</p>}</form>}</>
}

function QuickForm({title,children,onSubmit}:{title:string;children:React.ReactNode;onSubmit:(e:React.FormEvent<HTMLFormElement>)=>void}){return <form className="panel form-panel" onSubmit={onSubmit}><h2>{title}</h2><div className="form-grid">{children}</div><button className="primary">Save</button></form>}
function DocumentReview({role}:{role:string}){
 const [documents,setDocuments]=useState<DataRow[]>([]),[selected,setSelected]=useState<any>(null),[corrections,setCorrections]=useState<Record<number,any>>({}),[error,setError]=useState(''),[message,setMessage]=useState('')
 async function loadDocuments(){try{setDocuments(await call('/api/documents'))}catch(e:any){setError(e.message)}}
 useEffect(()=>{void loadDocuments()},[])
 async function openDocument(id:number){try{const item=await call(`/api/documents/${id}`);setSelected(item);setCorrections(Object.fromEntries((item.extraction?.evidence||[]).map((_:any,i:number)=>[i,{decision:'ACCEPT',corrected_quote:'',corrected_label:'',note:''}]))) }catch(e:any){setError(e.message)}}
 async function upload(e:React.FormEvent<HTMLFormElement>){e.preventDefault();const form=e.currentTarget;setError('');setMessage('');const f=new FormData(form);const file=f.get('file');if(!(file instanceof File)||!file.size){setError('Choose a document first');return}try{const item=await call('/api/documents/upload',{method:'POST',body:f});setMessage('Document extracted and saved to the review queue.');await loadDocuments();await openDocument(item.id);form.reset()}catch(e:any){setError(e.message)}}
 async function saveReview(e:React.FormEvent<HTMLFormElement>){e.preventDefault();if(!selected)return;const form=new FormData(e.currentTarget);const body={review_status:form.get('review_status'),review_note:form.get('review_note'),corrections:Object.entries(corrections).map(([index,value])=>({evidence_index:Number(index),...value}))};try{const item=await call(`/api/documents/${selected.id}/review`,{method:'PATCH',body:JSON.stringify(body)});setSelected({...selected,...item});setMessage('Reviewer decisions saved to the audit history.');await loadDocuments()}catch(e:any){setError(e.message)}}
 async function removeDocument(){if(!selected||!window.confirm('Delete the stored extracted text and review record?'))return;try{await call(`/api/documents/${selected.id}`,{method:'DELETE'});setSelected(null);setMessage('Document text and review record deleted.');await loadDocuments()}catch(e:any){setError(e.message)}}
 return <>
  <form className="panel form-panel" onSubmit={upload}>
   <h2>Upload a synthetic policy document</h2>
   <p>Accepts UTF-8 text, PDF, or DOCX up to 5 MB. Only extracted text and review evidence are stored; the original file bytes are discarded. Use synthetic content only, and delete extracted text when the review is complete.</p>
   <label>Document file<input name="file" type="file" accept=".txt,.pdf,.docx" required /></label>
   <button className="primary">Extract and add to review queue</button>
   {error&&<p className="error" role="alert">{error}</p>}{message&&<p className="success" role="status">{message}</p>}
  </form>
  <section className="panel"><h2>Review queue</h2>{documents.length? <ul className="document-list">{documents.map((doc)=> <li key={doc.id}><button className="text-button" onClick={()=>void openDocument(doc.id)}>{doc.filename}</button><span className="pill">{doc.review_status}</span><small>{doc.media_type} · {doc.size_bytes} bytes · {new Date(doc.created_at).toLocaleString()}</small></li>)}</ul>:<Empty title="No documents awaiting review" body="Upload a synthetic policy file to see extracted evidence and reviewer decisions."/>}</section>
  {selected&&<form className="panel form-panel" onSubmit={saveReview}>
   <div className="panel-title"><div><h2>{selected.filename}</h2><p className="muted">SHA-256 {selected.sha256}</p></div><span className="pill amber">{selected.extraction?.provider} · review required</span></div>
   <p>{selected.extraction?.summary}</p><label>Review status<select name="review_status" defaultValue={selected.review_status}><option value="IN_REVIEW">In review</option><option value="NEEDS_CHANGES">Needs changes</option><option value="ACCEPTED">Accepted by reviewer</option><option value="REJECTED">Rejected by reviewer</option></select></label>
   <label>Reviewer note<textarea name="review_note" defaultValue={selected.review_note} maxLength={4000}/></label>
   <h3>Candidate evidence</h3>
   {(selected.extraction?.evidence||[]).map((item:any,index:number)=><fieldset className="evidence-review" key={`${item.start}-${index}`}><legend>Candidate {index+1} · {item.label}</legend><blockquote>{item.quote}</blockquote><small>Character range {item.start}–{item.end}</small><label>Reviewer decision<select aria-label={`Decision for candidate ${index+1}`} value={corrections[index]?.decision||'ACCEPT'} onChange={e=>setCorrections({...corrections,[index]:{...corrections[index],decision:e.target.value}})}><option value="ACCEPT">Accept candidate</option><option value="REJECT">Reject candidate</option><option value="EDIT">Edit quoted evidence</option></select></label>{corrections[index]?.decision==='EDIT'&&<><label>Corrected exact quote<textarea aria-label={`Corrected quote for candidate ${index+1}`} value={corrections[index]?.corrected_quote||''} onChange={e=>setCorrections({...corrections,[index]:{...corrections[index],corrected_quote:e.target.value}})}/></label><label>Corrected label<input aria-label={`Corrected label for candidate ${index+1}`} value={corrections[index]?.corrected_label||''} onChange={e=>setCorrections({...corrections,[index]:{...corrections[index],corrected_label:e.target.value}})}/></label></>}</fieldset>)}
   <details><summary>Extracted text</summary><pre className="extracted-text">{selected.extracted_text}</pre></details>
   <div className="button-row"><button className="primary">Save review decisions</button>{['administrator','privacy_officer'].includes(role)&&<button type="button" className="danger" onClick={()=>void removeDocument()}>Delete stored text</button>}</div>
   {selected.reviewed_by&&<p className="muted">Last reviewed by {selected.reviewed_by}</p>}
  </form>}
 </>
}

function RightsRequests({data,role,onSave}:{data:any;role:string;onSave:(path:string,body:Record<string,unknown>,section:string)=>void}){
 async function takeAction(requestId:number,form:HTMLFormElement){const f=new FormData(form);try{await call(`/api/rights-requests/${requestId}/actions`,{method:'POST',body:JSON.stringify({action:f.get('action'),note:f.get('note'),value:f.get('value')})});form.reset();window.dispatchEvent(new Event('privacyops-refresh'))}catch(e:any){window.alert(e.message)}}
 return <>
  <section className="panel"><div className="panel-title"><h2>Data principal requests</h2><span className="pill">Deadlines are configurable</span></div>
   {data?.length?data.map((request:DataRow)=>{
     const actionId=`request-action-${request.id}`
     return <article className="request-card" key={request.id}>
      <div className="panel-title"><h3>Request #{request.id} · {request.request_type}</h3><span className="pill">{request.status}</span></div>
      <p>{request.subject_ref} · verification: {request.verification_status} · assigned: {request.assigned_to} · deadline: {request.deadline||'Not set'}</p>
      {request.exception_reason&&<p><b>Exception:</b> {request.exception_reason}</p>}
      {request.decision&&<p><b>Decision:</b> {request.decision}</p>}
      <details><summary>Request history ({request.history?.length||0})</summary><ol>{(request.history||[]).map((entry:any,index:number)=><li key={index}>{entry.at} · {entry.by} · {entry.action||'Update'} · {entry.note||JSON.stringify(entry.changes||{})}</li>)}</ol></details>
      {role!=='data_principal'&&<form className="action-form" onSubmit={e=>{e.preventDefault();void takeAction(request.id,e.currentTarget)}}>
       <label htmlFor={`${actionId}-type`}>Action type</label>
       <select id={`${actionId}-type`} name="action"><option value="NOTE">Add note</option><option value="ASSIGN">Assign officer</option><option value="VERIFY">Set identity verification</option><option value="ESCALATE">Escalate request</option><option value="EXCEPTION">Record exception</option><option value="DECISION">Record decision and resolve</option></select>
       <label htmlFor={`${actionId}-value`}>Action value</label>
       <input id={`${actionId}-value`} name="value" placeholder="Assignee, verification state, or decision"/>
       <label htmlFor={`${actionId}-note`}>Action note</label>
       <textarea id={`${actionId}-note`} name="note" required maxLength={4000}/>
       <button className="text-button">Save action</button>
      </form>}
     </article>
   }):<Empty title="No requests yet" body="Submit a synthetic request to start a request history."/>}
   <p className="muted">No universal statutory deadline is assumed. Configure a deadline only after applicability review.</p>
  </section>
  <QuickForm title="Submit a synthetic request" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);onSave('/api/rights-requests',{subject_ref:f.get('subject_ref'),request_type:f.get('request_type'),details:f.get('details'),deadline:f.get('deadline')||null},'Rights requests')}}><label>Synthetic subject<input name="subject_ref" defaultValue="SYNTH-PRINCIPAL-001" required/></label><label>Request type<select name="request_type"><option>ACCESS</option><option>CORRECTION</option><option>ERASURE</option><option>GRIEVANCE</option><option>OTHER_REQUIRES_REVIEW</option></select></label><label>Configured deadline (optional)<input name="deadline" type="date"/></label><label className="span-two">Request details<textarea name="details"/></label></QuickForm>
 </>
}

function rows(data:any,fields:[string,string][],onAction?:(row:DataRow)=>void,actionLabel='Update'){return data?.length?<div className="table-wrap"><table><thead><tr>{fields.map(([k,l])=><th key={k}>{l}</th>)}{onAction&&<th>Action</th>}</tr></thead><tbody>{data.map((row:DataRow)=><tr key={row.id}>{fields.map(([k])=><td key={k}>{String(row[k]??'—')}</td>)}{onAction&&<td><button className="text-button" onClick={()=>onAction(row)}>{actionLabel}</button></td>}</tr>)}</tbody></table></div>:<Empty title="Nothing here yet" body="Records will appear as your workspace is populated."/>}
function Empty({title,body}:{title:string;body:string}){return <div className="empty"><span className="empty-icon"><Database size={20}/></span><b>{title}</b><p>{body}</p></div>}

