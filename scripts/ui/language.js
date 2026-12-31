"use strict";
// Translate application labels only. Keep source values and JSON evidence unchanged.
let language="en";
const words=new Map();
for(const entry of `
Gross · map orders and payments visually|Brut · associer commandes et versements|الإجمالي · تعيين الطلبات والدفعات
Choose orders and gross payments. Map both tabs, enter the currency and preview.|Choisissez les commandes et les versements bruts. Associez les deux onglets, puis indiquez la devise et prévisualisez.|اختر الطلبات والدفعات الإجمالية. عيّن أعمدة الملفين وأدخل العملة ثم اعرض المعاينة.
Still needed|Champs manquants|الحقول الناقصة
UTF-16 with BOM|UTF-16 avec BOM|UTF-16 مع BOM
Space|Espace|مسافة
Non-breaking space|Espace insécable|مسافة غير قابلة للكسر
Narrow non-breaking space|Espace fine insécable|مسافة ضيقة غير قابلة للكسر
Assign the payment ID and order ID separately. Ignore only unrelated columns.|Distinguez les identifiants du versement et de la commande. Ignorez uniquement les colonnes sans rapport.|عيّن معرّف الدفعة ومعرّف الطلب كلًا على حدة. تجاهل الأعمدة غير المرتبطة فقط.
First 10 accepted rows per file. Check IDs and amounts against the originals.|10 premières lignes acceptées par fichier. Vérifiez les identifiants et montants sur les originaux.|أول ١٠ صفوف مقبولة لكل ملف. قارن المعرّفات والمبالغ بالأصول.
Rejected|Rejetées|المرفوضة
Ignored columns|Colonnes ignorées|الأعمدة المتجاهلة
Ignored columns are excluded. Check for missing financial evidence.|Les colonnes ignorées sont exclues. Vérifiez qu’aucune donnée financière ne manque.|تُستبعد الأعمدة المتجاهلة. تأكد من عدم فقدان أدلة مالية.
Line|Ligne|السطر
I confirm gross payments before fees, the same period and the displayed currency.|Je confirme les versements bruts avant frais, la même période et la devise affichée.|أؤكد أن الدفعات إجمالية قبل الرسوم ولنفس الفترة وبالعملة المعروضة.
Confirm and audit gross payments|Confirmer et vérifier les versements bruts|أكّد وراجع الدفعات الإجمالية
Private mapping includes headings and status labels. Reuse in Gross with mapping JSON.|Le fichier privé contient les en-têtes et états. Réutilisez-le avec le mode brut JSON.|يتضمن الملف الخاص العناوين والحالات. استخدمه مع وضع الإجمالي JSON.
No audit released. Check both files, IDs, amounts and status meanings.|Aucun bilan. Vérifiez les deux fichiers, les identifiants, les montants et les états.|لم يصدر تدقيق. راجع الملفين والمعرّفات والمبالغ ومعاني الحالات.
Stop server|Arrêter le serveur|إيقاف الخادم
Stop the local server and clear this page?|Arrêter le serveur local et effacer cette page ?|هل تريد إيقاف الخادم المحلي ومسح الصفحة؟
Server stopped. Close this tab.|Serveur arrêté. Fermez cet onglet.|توقف الخادم. أغلق علامة التبويب.
Mapped rows|Lignes associées|الصفوف المعيّنة
Distinct payments|Versements distincts|الدفعات الفريدة
Distinct orders|Commandes distinctes|الطلبات الفريدة
Repeated rows count once per ID. Check the references.|Chaque identifiant répété est compté une fois. Vérifiez les références.|يُحسب كل معرّف مكرر مرة واحدة. تحقق من المراجع.
Review courier payments|Vérifier les versements du transporteur|مراجعة دفعات شركة التوصيل
Compare cash-on-delivery records on this computer.|Comparez les encaissements à la livraison sur cet ordinateur.|قارن سجلات الدفع عند الاستلام على هذا الجهاز.
Try a net example|Essayer un exemple de règlement|جرّب مثالاً للتسوية
1 · Choose your records|1 · Choisir les fichiers|١ · اختر الملفات
Review type|Type de contrôle|نوع المراجعة
Check one CSV · what else do I need?|Un CSV · quelles pièces manquent ?|فحص ملف CSV واحد · ما السجلات الناقصة؟
Gross · canonical orders and payments|Brut · commandes et versements standard|الإجمالي · الطلبات والدفعات القياسية
Gross · CSV / XLSX with mapping JSON|Brut · CSV / XLSX et correspondance JSON|الإجمالي · CSV أو XLSX مع تعيين JSON
Net · settlement by batch|Net · règlement par lot|الصافي · تسوية حسب الدفعة
Net · map CSV columns visually|Net · associer les colonnes CSV|الصافي · تعيين أعمدة CSV
Net · CSV / XLSX with mapping JSON|Net · CSV / XLSX et correspondance JSON|الصافي · CSV أو XLSX مع تعيين JSON
EXPERIMENTAL · PDF arithmetic|EXPÉRIMENTAL · calculs PDF|تجريبي · حسابات فاتورة PDF
One CSV or TSV file|Un fichier CSV ou TSV|ملف CSV أو TSV واحد
Check the structure and see which records to request. No balances will be calculated.|Vérifiez la structure et identifiez les pièces à demander. Aucun solde calculé.|تحقق من البنية واعرف السجلات المطلوبة. لن تُحسب الأرصدة.
Encoding|Encodage|الترميز
Delimiter|Séparateur|الفاصل
Choose…|Choisir…|اختر…
Comma|Virgule|فاصلة
Semicolon|Point-virgule|فاصلة منقوطة
Tab|Tabulation|جدولة
Dot|Point|نقطة
Decimal mark|Séparateur décimal|الفاصل العشري
Text PDF · up to 2 MiB|PDF texte · 2 Mio maximum|ملف PDF نصي · حتى ٢ ميبيبايت
Printed layout|Disposition imprimée|التنسيق المطبوع
Positioned table · 6 columns|Tableau fixe · 6 colonnes|جدول ثابت · ٦ أعمدة
Select the exact positioned table or a pipe layout. No scans. Arithmetic only, no payment verification.|Choisissez le format exact. Aucun scan. Contrôle des calculs uniquement, sans preuve de paiement.|اختر التنسيق المطابق. لا صور ممسوحة. الفحص حسابي فقط ولا يثبت الدفع.
I checked the layout, full delivered COD and delivery fees only.|J’ai vérifié le format, les encaissements intégraux et les seuls frais de livraison.|تحققت من التنسيق والتحصيل الكامل ورسوم التوصيل فقط.
Check arithmetic →|Vérifier les calculs →|تحقق من الحسابات ←
Check evidence →|Vérifier les pièces →|افحص الأدلة ←
Run review →|Lancer le contrôle →|ابدأ المراجعة ←
Preview import →|Prévisualiser →|معاينة الاستيراد ←
Ready for files|Prêt à commencer|جاهز لاستقبال الملفات
Your balances, exceptions and downloads will appear here. Try the example to see a synthetic settlement.|Les soldes, anomalies et téléchargements apparaîtront ici. Essayez une simulation.|ستظهر الأرصدة والاستثناءات والتنزيلات هنا. جرّب مثال التسوية الافتراضي.
Keep downloads private. Reports contain IDs and amounts. This tool does not verify bank receipts.|Gardez les rapports confidentiels. Ils contiennent des identifiants et montants. Aucun crédit bancaire n’est vérifié.|حافظ على سرية التنزيلات. تحتوي التقارير على معرّفات ومبالغ. لا تتحقق الأداة من وصول الأموال إلى البنك.
Canonical CSV or plain XLSX · 2 MiB per file. Use text for IDs.|CSV standard ou XLSX simple · 2 Mio par fichier. Identifiants en texte.|ملفات CSV قياسية أو XLSX بسيطة · حتى ٢ ميبيبايت لكل ملف. استخدم نصوصًا للمعرّفات.
Select three CSVs, map the columns, then confirm the details.|Choisissez trois CSV, associez les colonnes et confirmez.|اختر ثلاثة ملفات CSV وعيّن الأعمدة ثم أكّد التفاصيل.
Three CSV or XLSX files and JSON. Select visible sheets and a separate payout statement.|Trois CSV ou XLSX et un JSON. Feuilles visibles et relevé de versements indépendant.|ثلاثة ملفات CSV أو XLSX وملف JSON. اختر أوراقًا ظاهرة وكشف دفعات مستقلًا.
CSV or XLSX and JSON. Review the mapped records before using copies.|CSV ou XLSX et JSON. Vérifiez les lignes avant d’utiliser les copies.|ملفات CSV أو XLSX مع JSON. راجع السجلات قبل استخدام النسخ.
Orders|Commandes|الطلبات
Gross remittances|Versements bruts|الدفعات الإجمالية
Mapping JSON|Correspondance JSON|تعيين JSON
Collections and deductions|Encaissements et retenues|التحصيل والخصومات
Reported payouts|Versements déclarés|الدفعات المسجلة
Worksheet|Feuille|ورقة العمل
Choose sheet…|Choisir une feuille…|اختر ورقة…
2 · Confirm the details|2 · Confirmer les données|٢ · أكّد التفاصيل
Currency|Devise|العملة
Month|Mois|الشهر
Evidence through month end|Couverture à la fin du mois|اكتمال الأدلة حتى نهاية الشهر
Select coverage|Choisir la couverture|اختر مستوى التغطية
All orders, lines and payouts complete|Commandes, opérations et versements complets|كل الطلبات والحركات والدفعات مكتملة
Incomplete or uncertain|Incomplète ou incertaine|ناقصة أو غير مؤكدة
Only eligible fees and courier-paid refunds are deducted.|Seuls les frais admissibles et les remboursements payés par le transporteur sont déduits.|تُخصم الرسوم المؤهلة والمبالغ التي ردّتها شركة التوصيل فقط.
Collections are gross COD and payouts are net for this month.|Encaissements bruts et versements nets pour ce mois.|التحصيل إجمالي والدفعات صافية لهذا الشهر.
Remittances are gross COD before fees, in the same currency and export window.|Versements bruts avant frais, même devise et même période.|الدفعات إجمالية قبل الرسوم وبنفس العملة والفترة.
Checking records|Vérification en cours|جارٍ التحقق
Reading files locally…|Lecture locale des fichiers…|قراءة الملفات محليًا…
Balance difference · review required|Écart de montant · à vérifier|فرق مالي · يتطلب المراجعة
Inputs complete within contract|Données complètes selon les critères|البيانات مكتملة وفق الشروط
Input gaps · review exceptions|Données manquantes ou invalides · à vérifier|بيانات ناقصة أو غير صالحة · راجع الاستثناءات
Check outstanding and excess amounts separately against payment records.|Vérifiez séparément les soldes dus et les trop-perçus avec les relevés.|قارن المبالغ المتبقية والزائدة كلًا على حدة بسجلات الدفع.
Only eligible records are compared. Resolve exceptions before relying on balances.|Seules les lignes admissibles sont comparées. Corrigez les anomalies avant d’utiliser les soldes.|المقارنة تخص السجلات المقبولة فقط. عالج الاستثناءات قبل الاعتماد على الأرصدة.
Synthetic example|Exemple fictif|مثال افتراضي
Settlement|Règlement|التسوية
Mapping preview|Aperçu des correspondances|معاينة التعيين
Gross audit|Contrôle brut|مراجعة الإجمالي
Full coverage declared|Couverture complète déclarée|تغطية كاملة حسب الإقرار
Incomplete coverage|Couverture incomplète|تغطية ناقصة
Expected net|Net attendu|الصافي المتوقع
Reported paid|Versement déclaré|المدفوع المسجل
Outstanding|Solde dû|المتبقي
Collected|Encaissé|المحصّل
Eligible fees|Frais admissibles|الرسوم المؤهلة
Courier refunds|Remboursé par le transporteur|مبالغ ردّتها شركة التوصيل
Delivered|Livré|تم التسليم
Remitted|Versé|المحوّل
Overpayment|Trop-perçu|المبلغ الزائد
Delivered face|Valeur livrée|قيمة الطلبات المسلّمة
Refused face (not a loss)|Valeur refusée (hors pertes)|قيمة الطلبات المرفوضة (ليست خسارة)
Batch|Lot|الدفعة
Expected|Attendu|المتوقع
Paid|Versé|المدفوع
Overpaid|Excédent|الزائد
No comparable batches. Balances are unavailable.|Aucun lot comparable. Soldes indisponibles.|لا توجد دفعات قابلة للمقارنة. الأرصدة غير متاحة.
Review items|Points à vérifier|عناصر للمراجعة
Row references · first 20 per file|Références · 20 premières lignes par fichier|مراجع أول ٢٠ صفًا لكل ملف
Source files & SHA-256|Fichiers sources et SHA-256|الملفات الأصلية وبصمة SHA-256
Download the full reports and source references.|Téléchargez les rapports et leurs références.|نزّل التقارير الكاملة ومراجع المصادر.
Extra columns ignored. Check the mapping.|Colonnes supplémentaires ignorées. Vérifiez les correspondances.|تم تجاهل أعمدة إضافية. تحقق من التعيين.
Preview · confirmation required|Aperçu · confirmation requise|معاينة · يلزم التأكيد
Provisional · import blocked|Provisoire · import bloqué|مؤقت · تعذّر الاستيراد
Net import|Import net|استيراد الصافي
Mapped|Associées|صفوف معيّنة
No settlement or CSV copies produced. Correct the source or mapping and preview again.|Aucun calcul ni copie CSV. Corrigez les données ou les correspondances et relancez l’aperçu.|لم تتم التسوية أو إنشاء نسخ CSV. صحح المصدر أو التعيين ثم أعد المعاينة.
Inspect the first 10 rows above and the full import.json below. Confirm IDs, amounts, event meanings and ignored columns against your mapping.|Vérifiez les 10 premières lignes et import.json. Confirmez les identifiants, montants, opérations et colonnes ignorées.|راجع أول ١٠ صفوف وملف import.json. تحقق من المعرّفات والمبالغ ومعاني الحركات والأعمدة المتجاهلة.
Confirm import and compare payouts|Confirmer et comparer les versements|أكّد الاستيراد وقارن الدفعات
Fatal · no report|Échec · aucun rapport|تعذّر إنشاء التقرير
Fatal · cannot read workbook|Impossible de lire le classeur|تعذّرت قراءة المصنف
More evidence needed · no settlement|Pièces manquantes · aucun règlement|أدلة ناقصة · لا تسوية
Provider compatibility unverified|Compatibilité transporteur non vérifiée|التوافق مع شركات التوصيل غير مؤكد
Source SHA-256|Empreinte SHA-256|بصمة المصدر SHA-256
↓ Download checklist|↓ Télécharger la liste|↓ تنزيل قائمة التحقق
Documented waybill labels present|Libellés de bordereau détectés|عناوين بوليصة الشحن موجودة
Custom columns require explicit mapping|Associez les colonnes personnalisées|عيّن الأعمدة المخصصة بوضوح
Reconciliation worksheet labels present|Libellés de rapprochement détectés|عناوين ورقة المطابقة موجودة
Flagged source lines · first 20|Lignes signalées · 20 premières|أول ٢٠ سطرًا يحتاج إلى مراجعة
Payment unverified · no settlement|Paiement non vérifié · aucun règlement|الدفع غير مؤكد · لا تسوية
Document arithmetic matched|Calculs concordants|الحسابات متطابقة
Unexplained discrepancy|Écart inexpliqué|فرق غير مفسّر
Incomplete invoice check|Contrôle incomplet|فحص الفاتورة غير مكتمل
Check page layout, labels, currency and decimal mark.|Vérifiez le format, les libellés, la devise et les décimales.|تحقق من التنسيق والعناوين والعملة والفاصل العشري.
Evidence still needed|Pièces encore nécessaires|الأدلة اللازمة
Source pages and lines|Pages et lignes|الصفحات والأسطر
↓ Download arithmetic check|↓ Télécharger le contrôle|↓ تنزيل نتيجة الحساب
Obtain independent orders with shipment IDs, statuses and face amounts.|Demandez les commandes avec identifiants, états et montants.|اطلب سجل الطلبات المستقل مع المعرّفات والحالات والقيم.
Request itemized evidence for deductions, returns and adjustments.|Demandez le détail des retenues, retours et ajustements.|اطلب تفاصيل الخصومات والمرتجعات والتعديلات.
Obtain independent recorded payouts and batch links. Verify bank credits separately.|Obtenez les versements liés aux lots. Vérifiez séparément les crédits bancaires.|اطلب الدفعات المستقلة وروابطها بالدفعات المجمعة. تحقق من الإيداعات البنكية بشكل منفصل.
Map your exports|Associer les colonnes|تعيين أعمدة الملفات
Select each file’s format. Headers and chosen labels appear only in this editor.|Indiquez chaque format. Les en-têtes et valeurs restent dans cet éditeur.|اختر تنسيق كل ملف. تظهر العناوين والتسميات المختارة في هذا المحرر فقط.
Detail|Détail|التفاصيل
Payouts|Versements|الدفعات
Decimal|Décimales|العشري
Grouping|Milliers|الآلاف
Layout|Disposition|التنسيق
None|Aucun|بدون
One row per movement|Une ligne par opération|صف لكل حركة
One row per shipment|Une ligne par envoi|صف لكل شحنة
Read column names|Lire les en-têtes|اقرأ أسماء الأعمدة
Assign each column|Associer chaque colonne|عيّن كل عمود
Ignore · unrelated|Ignorer · sans rapport|تجاهل · غير مرتبط
Read selected labels|Lire les libellés choisis|اقرأ التسميات المحددة
Confirm label meanings|Confirmer la signification|أكّد معاني التسميات
Order ID|Identifiant commande|معرّف الطلب
Event ID|Identifiant opération|معرّف الحركة
Batch ID|Identifiant lot|معرّف الدفعة
Payment ID|Identifiant versement|معرّف التحويل
Status|État|الحالة
Amount|Montant|المبلغ
Movement type|Type d’opération|نوع الحركة
Gross collection|Encaissement brut|إجمالي التحصيل
Eligible fee|Frais admissibles|رسم مؤهل
Courier-paid refund|Remboursement du transporteur|مبلغ ردّته شركة التوصيل
Refused|Refusé|مرفوض
Cancelled|Annulé|ملغى
Pending|En attente|قيد الانتظار
Posted movement|Opération comptabilisée|حركة مسجلة
Executed payment|Versement exécuté|دفعة منفذة
Choose each file convention and layout.|Choisissez les formats et la disposition.|حدّد التنسيق والفواصل لكل ملف.
Select the matching CSV or TSV file first.|Choisissez d’abord le CSV ou TSV correspondant.|اختر ملف CSV أو TSV المناسب أولًا.
Deliveries|Livraisons|الشحنات المسلّمة
Delivery fees|Frais de livraison|رسوم التوصيل
Printed|Imprimé|المطبوع
Difference|Écart|الفرق
Check excess payments against the original references.|Contrôlez les versements excédentaires avec les références d’origine.|راجع الدفعات الزائدة باستخدام المراجع الأصلية.
Exact canonical header|En-tête standard|عنوان قياسي مطابق
Only ignore unrelated columns. The next step displays distinct labels from your selected status and movement columns.|Ignorez uniquement les colonnes sans rapport. Ensuite, vérifiez les libellés des états et opérations.|تجاهل الأعمدة غير المرتبطة فقط. راجع بعدها تسميات الحالة والحركة.
Assign or explicitly ignore each source column.|Associez ou ignorez chaque colonne.|عيّن أو تجاهل كل عمود بوضوح.
Assign each required field only once.|Associez chaque champ une seule fois.|عيّن كل حقل مرة واحدة فقط.
Read the selected labels.|Lisez les libellés choisis.|اقرأ التسميات المحددة.
Choose a meaning for every label.|Indiquez le sens de chaque libellé.|اختر معنى كل تسمية.
Mapped. Check the other files and confirm your declarations.|Colonnes associées. Vérifiez les autres fichiers et confirmez.|تم التعيين. راجع الملفات الأخرى ثم أكّد التفاصيل.
Optional private mapping file includes source headers and status labels. Reuse in Net · CSV / XLSX with mapping JSON.|Le JSON privé contient les en-têtes et états. Réutilisez-le pour les imports nets.|يتضمن ملف التعيين الخاص العناوين والحالات. يمكن استخدامه لاستيراد الصافي.
Save private mapping JSON|Enregistrer le JSON privé|حفظ تعيين JSON الخاص
`.trim().split("\n")){
  const [en,fr,ar]=entry.split("|");
  words.set(en,{fr,ar});
}
function tr(text){return words.get(text)?.[language] ?? text;}
const originals=[];
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(walker.nextNode()){
  const node=walker.currentNode, key=node.data.trim();
  if(words.has(key)) originals.push([node,key]);
}
function translatePage(locale){
  language=locale;
  document.documentElement.lang=locale;
  document.documentElement.dir=locale==="ar"?"rtl":"ltr";
  for(const [node,key] of originals) node.data=tr(key);
}
function local(fr,ar){return language==="fr"?fr:ar;}
function guidance(text){
  if (/encoding|delimiter|BOM|decoding/i.test(text)) return local("Vérifiez l’encodage, le séparateur et le BOM du fichier.","تحقق من الترميز والفاصل وعلامة BOM.");
  if (/header/i.test(text)) return local("Vérifiez la première ligne et les noms de colonnes uniques.","راجع الصف الأول وتأكد من عدم تكرار أسماء الأعمدة.");
  if (/sheet|xlsx|workbook|row|formula|Excel/i.test(text)) return local("Choisissez une feuille visible sans formules. Identifiants en texte, montants à deux décimales maximum.","اختر ورقة ظاهرة بلا صيغ. استخدم معرّفات نصية ومبالغ بمنزلتين عشريتين كحد أقصى.");
  return local("Vérifiez les fichiers, la devise, les colonnes et les déclarations.","راجع الملفات والعملة والأعمدة والإقرارات.");
}
function finding(text){
  if(language==="en") return text;
  for(const [pattern,fr,ar] of [
    [/^Keep COD|^Separate financial/,"Distinguez état financier et livraison. Aucun ne prouve le paiement.","ميّز بين حالة الدفع والتوصيل. لا تثبت أي منهما وصول الأموال."],
    [/^Confirm a stable|^Obtain a verified|^Verify order/,"Reliez commande, opération unique et lot. Un bordereau peut se répéter.","اربط الطلب والحركة الفريدة والدفعة. قد تتكرر بوليصة الشحن."],
    [/^Obtain itemized/,"Détaillez frais et remboursements du transporteur. Excluez avances et annulations de livraison.","افصل الرسوم والمبالغ التي ردّها الناقل عن السلف وعكس التسليم."],
    [/^Confirm currency|^Confirm the settlement/,"Confirmez devise et mois du règlement, sans déduction à partir des dates.","أكّد العملة وشهر التسوية دون استنتاجهما من التواريخ."],
    [/^Get the store/,"Demandez les commandes, identifiants, états et montants d’origine.","اطلب سجل الطلبات الأصلي ومعرّفاتها وحالاتها ومبالغها."],
    [/^Get an independent|^Verify these|^An allocated/,"Demandez les versements exécutés, leurs références, lots et montants. Un calcul ne prouve aucun paiement.","اطلب تفاصيل الدفعات المنفذة ومراجعها ومبالغها. الحساب لا يثبت الدفع."],
    [/^Confirm complete/,"Vérifiez un mois complet et une seule devise à deux décimales. Isolez les ajustements.","تحقق من تغطية شهر كامل وعملة واحدة بمنزلتين عشريتين. افصل التعديلات."],
    [/^Review flagged|^No data/,"Vérifiez les lignes signalées et obtenez les opérations détaillées.","راجع الأسطر المشار إليها واطلب الحركات المفصّلة."]
  ]) if(pattern.test(text))return local(fr,ar);
  return local("Reliez commandes et lots aux encaissements, frais admissibles et remboursements du transporteur. Aucun montant manquant ne vaut zéro.","اربط الطلبات والدفعات بالتحصيل والرسوم المؤهلة والمبالغ التي ردّها الناقل. لا تعتبر القيمة المفقودة صفرًا.");
}
