"""Reviewed scenario questions. Answers stay server-side until submission."""
_ROWS = [
 ('python-copy','Python','A shallow copy contains nested lists. What happens if a nested list is mutated?',['Both outer lists can observe it','Nested lists become immutable','All nested objects were copied'],0,'A shallow copy retains references to nested objects.'),
 ('sql-left','SQL','Which join retains unmatched left-side rows?',['INNER JOIN','LEFT JOIN','CROSS JOIN'],1,'LEFT JOIN retains unmatched left rows with NULL right-side values.'),
 ('git-secret','Git','A credential was committed publicly. What should happen first?',['Delete the local file','Revoke or rotate the credential','Rename the branch'],1,'Removing history does not invalidate copied credentials.'),
 ('js-closure','JavaScript','What lets a callback retain access to variables from its enclosing function?',['A closure','A CSS rule','An index'],0,'Closures retain the lexical environment where a function was created.'),
 ('api-auth','RESTful APIs','Where must resource authorization be enforced?',['Only in the browser','On the server for each request','Only on the login page'],1,'Check caller permissions against the requested resource server-side.'),
 ('docker-secret','Docker','How should a production container receive a secret?',['Bake it into the image','Use a runtime secret mechanism','Commit it in a Dockerfile'],1,'Runtime injection avoids putting credentials into image layers.'),
 ('react-state','React','State depends on previous state. Which update is safest?',['Mutate state directly','Use a functional updater','Reload the page'],1,'A functional updater receives the pending previous state.'),
 ('react-effect','React','An effect subscribes to an event. What should its cleanup do?',['Remove the subscription','Add another subscription','Change the component key'],0,'Cleanup prevents stale subscriptions and resource leaks.'),
 ('node-loop','Node.js','What can a long CPU-bound JavaScript loop do?',['Delay other event-loop callbacks','Run all callbacks in parallel','Block only database work'],0,'CPU work blocks its event loop; offload heavy work to workers.'),
 ('java-equals','Java','How should two String objects be compared for content?',['Using ==','Using equals()','Using memory addresses'],1,'equals compares content; == compares references.'),
 ('cpp-raii','C++','What is the key benefit of RAII?',['Resources follow object lifetime','Pointers need no ownership','All allocations become global'],0,'RAII ties resource cleanup to destructors and scope exit.'),
 ('ts-runtime','TypeScript','Does an interface validate incoming API JSON at runtime?',['Yes automatically','No, runtime validation is needed','Only for arrays'],1,'Type annotations are erased; external data needs runtime validation.'),
 ('postgres-index','PostgreSQL','What may improve selective equality lookups on a large table?',['An appropriate index checked with EXPLAIN','More duplicate rows','Removing WHERE'],0,'Inspect query plans and index write overhead.'),
 ('mongo-atomic','MongoDB','What update scope is atomic without a multi-document transaction?',['One document','Every collection together','Every cluster globally'],0,'Single-document writes are atomic.'),
 ('aws-iam','AWS','What permissions should an application service receive?',['Administrator everywhere','Least privilege for needed resources','A shared root credential'],1,'Grant only necessary actions on necessary resources.'),
 ('k8s-ready','Kubernetes','Which probe controls whether a pod receives service traffic?',['Readiness','A Git hook','An image label'],0,'Readiness gates traffic; liveness detects restart conditions.'),
 ('html-label','HTML','How do you associate a visible label with its input?',['Matching label for and input id','Color alone','Only a placeholder'],0,'Explicit labels provide accessible names and clickable targets.'),
 ('css-box','CSS','With border-box, what does width include?',['Content only','Content, padding and border','Margins too'],1,'Border-box excludes margins.'),
 ('linux-perm','Linux','What does chmod 600 permit?',['Owner read/write only','Everyone execute','Group write'],0,'600 grants owner read/write with no group or other permissions.'),
 ('dsa-search','Data Structures & Algorithms','What does standard binary search require?',['Sorted order','Random order','A linked cycle'],0,'Sorted order lets binary search discard half the search interval.'),
 ('next-secret','Next.js','Where should a private API key be used?',['Server-only code without a public environment prefix','Client bundle code','A public image URL'],0,'Keep private keys out of client bundles.'),
 ('fastapi-io','FastAPI','Why avoid blocking network I/O directly in an async endpoint?',['It can block the event loop','Async cannot use networks','It disables JSON'],0,'Use async clients or offload blocking calls to a worker thread.'),
 ('security-hash','Security','How should passwords be stored?',['Reversible encoding','Salted adaptive password hashes','Plaintext behind login'],1,'Use a unique salt and a suitable password hashing work factor.')
]
EXTRA_ITEMS={key:dict(skill=skill,question=question,options=options,correct=correct,explanation=explanation)
             for key,skill,question,options,correct,explanation in _ROWS}
