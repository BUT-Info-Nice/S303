#!/usr/bin/env python3
"""Génère les diagrammes PNG du rapport à partir de descriptions Python + Pillow.

Usage: python -m pip install Pillow && python projet/tests-manuels/generer_diagrammes_uml.py
Les figures sont générées dans projet/tests-manuels/uml/.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import textwrap

OUT = Path(__file__).resolve().parent / "uml"
OUT.mkdir(parents=True, exist_ok=True)
NAVY = "#10243A"
BLUE = "#1769AA"
TEAL = "#087E8B"
PURPLE = "#6952A3"
GREEN = "#27805A"
AMBER = "#B76B16"
RED = "#B54747"
INK = "#203247"
MUTED = "#607387"
BG = "#F4F7FB"
LINE = "#A8B7C7"
WHITE = "#FFFFFF"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size=22, bold=False):
    p = BOLD if bold else FONT
    try: return ImageFont.truetype(p, size)
    except OSError: return ImageFont.load_default()

def canvas(name, title, subtitle, w=2000, h=1200):
    im = Image.new("RGB", (w,h), BG); d = ImageDraw.Draw(im)
    d.rounded_rectangle((34,30,w-34,h-30), radius=26, fill=WHITE, outline="#DCE5EF", width=3)
    d.text((75,55), title, font=font(42,True), fill=NAVY)
    d.text((78,112), subtitle, font=font(21), fill=MUTED)
    d.line((75,158,w-75,158), fill="#DCE5EF", width=2)
    return im,d

def wrapped(draw, text, x, y, width, f, fill=INK, gap=7):
    # wrap by measured pixels, not character count
    lines=[]
    for paragraph in text.split("\n"):
        words=paragraph.split(); line=""
        for word in words:
            test=(line+" "+word).strip()
            if draw.textbbox((0,0),test,font=f)[2] <= width: line=test
            else:
                if line: lines.append(line)
                line=word
        lines.append(line)
    for line in lines:
        draw.text((x,y),line,font=f,fill=fill); y += f.size+gap
    return y

def box(d, xy, title, body, color=BLUE, fill="#F7FAFE", title_size=25, body_size=19, radius=18):
    x1,y1,x2,y2=xy
    d.rounded_rectangle(xy,radius=radius,fill=fill,outline=color,width=3)
    d.rounded_rectangle((x1,y1,x2,y1+54),radius=radius,fill=color)
    d.rectangle((x1,y1+35,x2,y1+54),fill=color)
    d.text((x1+18,y1+11),title,font=font(title_size,True),fill=WHITE)
    wrapped(d,body,x1+18,y1+70,x2-x1-36,font(body_size),INK)

def arrow(d, a, b, label="", color=BLUE, width=4, dashed=False):
    x1,y1=a; x2,y2=b
    if dashed:
        import math
        dx=x2-x1; dy=y2-y1; length=max(1,math.hypot(dx,dy)); ux=dx/length; uy=dy/length
        t=0
        while t<length-18:
            end=min(t+15,length-18); d.line((x1+ux*t,y1+uy*t,x1+ux*end,y1+uy*end),fill=color,width=width); t+=25
    else: d.line((x1,y1,x2,y2),fill=color,width=width)
    import math
    ang=math.atan2(y2-y1,x2-x1); L=17
    p1=(x2-L*math.cos(ang-.55),y2-L*math.sin(ang-.55)); p2=(x2-L*math.cos(ang+.55),y2-L*math.sin(ang+.55))
    d.polygon([b,p1,p2],fill=color)
    if label:
        mx=(x1+x2)//2; my=(y1+y2)//2-24
        bb=d.textbbox((mx,my),label,font=font(17,True)); d.rounded_rectangle((bb[0]-7,bb[1]-4,bb[2]+7,bb[3]+4),radius=6,fill=WHITE)
        d.text((mx,my),label,font=font(17,True),fill=color,anchor="mm")

def save(im,name):
    im.save(OUT/name,optimize=True,dpi=(180,180))

# 1 — System context
im,d=canvas("01-contexte-systeme.png","01 · Contexte système — C4 niveau 1","État livré documenté : application DataMining et systèmes externes de laboratoire; paiement et effets métier simulés selon la portée testée.",1900,1050)
box(d,(100,300,520,610),"Client / navigateur","Visiteur, client authentifié ou administrateur.\nParcourt les pages PHP rendues et utilise l’API même origine.",BLUE)
box(d,(730,240,1190,700),"Application DataMining","Site public · espace client · console admin\nPHP MVC maison, templates serveur, API JSON, sessions/CSRF, logique de commande et PDF.",TEAL,"#F2FBFA",28,21)
box(d,(1420,300,1790,610),"MariaDB","Base `datamining` : catalogue, clients, paniers en session, commandes, services, domaines, factures et notifications.",PURPLE,"#F8F6FD")
arrow(d,(520,390),(730,390),"HTTPS / HTML")
arrow(d,(730,550),(520,550),"JSON / PDF",TEAL)
arrow(d,(1190,450),(1420,450),"PDO · SQL",PURPLE)
box(d,(720,790,1200,960),"Services / environnement","Apache + PHP · VM de TP · Tailscale/Headscale\nSMTP/IMAP et sauvegarde sont documentés/testés séparément; distinguer labo et services externes.",AMBER,"#FFF9F0",24,18)
arrow(d,(955,700),(955,790),"déploiement / accès",AMBER)
box(d,(1400,790,1790,960),"Hors périmètre externe","Pas de banque/acquéreur réel ni registrar public. Le statut « actif » applicatif ne prouve pas une ressource externe.",RED,"#FFF7F6",22,18)
arrow(d,(1200,875),(1400,875),"intégrations réelles non revendiquées",RED,3,True)
save(im,"01-contexte-systeme.png")

# 2 — deployment
im,d=canvas("02-deploiement.png","02 · Déploiement physique — deux VM et zone de labo","Représentation logique d’après les dossiers et recettes; renseigner les noms/IP de l’environnement final uniquement dans une annexe non publique si indispensable.",2000,1160)
box(d,(120,250,850,780),"VM serveur · sae-server","Zone serveur / réseau privé\n\nApache HTTPS → front controller PHP\n\n`projet/back/public/index.php`\nRouter → Controllers → Models / Services\n\nPDO → MariaDB\n\nStockage PDF · sauvegardes\nSMTP/IMAP configurés/testés selon les recettes\n\nProvisionnement applicatif : lignes de service en base; les effets système doivent être décrits selon le test isolé, pas supposés.",TEAL,"#F2FBFA",28,21)
box(d,(1150,250,1880,780),"VM cliente · sae-client / poste de recette","Navigateur Chromium / Firefox / WebKit\n\nAccès HTTPS au nom de recette\n\nTests Playwright / curl / SSH\n\nRésolution DNS locale et certificat de labo selon l’environnement\n\nTailscale/Headscale assure le chemin privé lorsque présent; ne pas publier clés, jetons ni identifiants.",BLUE,"#F4F8FE",28,21)
arrow(d,(850,440),(1150,440),"HTTP(S) · mêmes routes publiques",BLUE)
arrow(d,(1150,610),(850,610),"HTML / JSON / PDF",TEAL)
box(d,(720,875,1280,1050),"Périmètre réseau contrôlé","VMs de cours et services isolés; les essais de restauration/provisioning utilisent des environnements jetables lorsque le rapport de test le précise.",AMBER,"#FFF9F0",23,19)
arrow(d,(850,780),(900,875),"accès admin / SSH selon recette",AMBER)
arrow(d,(1150,780),(1100,875),"tests client",AMBER)
box(d,(1400,875,1880,1050),"Internet public · hors preuve","Aucune preuve fournie ici d’un paiement bancaire, d’un registrar, ni d’une livraison mail Internet. Ne pas confondre service de labo et fournisseur public.",RED,"#FFF7F6",22,18)
arrow(d,(1280,960),(1400,960),"frontière de confiance",RED,3,True)
save(im,"02-deploiement.png")

# 3 — component architecture
im,d=canvas("03-composants-mvc.png","03 · Composants logiciels — MVC PHP réellement livré","Vue serveur PHP + JavaScript natif pour interactions; API JSON même origine; sans framework applicatif identifié à l’audit du dépôt.",2000,1200)
box(d,(90,260,440,710),"Navigateur / Vue","Templates HTML rendus par PHP\nCSS design system\nJavaScript natif : app.js, api.js, admin.js\nÉtat de session côté serveur\n\nPages client, public et admin.",BLUE,"#F4F8FE",25,20)
box(d,(570,220,1020,500),"Entrée HTTP","Apache rewrite / routes\n`public/index.php`\n`Core/Router.php`\n`Request` · `Response`\n`PageController` → `View::render()`",TEAL,"#F2FBFA",25,19)
box(d,(570,590,1020,1000),"Contrôleurs","Auth · Offer · Cart · Order\nDashboard · Service · Invoice\nClientNotification\nAdminManagement · AdminInvoice\n\nValidation HTTP, authentification/autorisation, orchestration et réponses.",PURPLE,"#F8F6FD",25,19)
box(d,(1170,250,1530,500),"Services métier","Provisionner\nFacturePdf\nFactureNotification\nSystemProvisioningGateway\n\nResponsabilités spécialisées; degré d’intégration à décrire selon les tests.",AMBER,"#FFF9F0",24,19)
box(d,(1170,620,1530,970),"Modèles / domaine","Client · Offre · Commande\nService · Domaine · Facture\nAvoir\n`Core/Model` · `Database`\n\nAccès aux données PDO; contrôleurs admin et certaines routes ont aussi des requêtes SQL directes.",GREEN,"#F3FAF5",24,19)
box(d,(1670,390,1920,800),"MariaDB","Schéma SQL + migrations\n\nTables métier; commandes et lignes transactionnelles au niveau modèle. Le workflow multi-étape complet n’est pas à décrire comme atomique sans preuve.",NAVY,"#F3F6F9",23,18)
arrow(d,(440,430),(570,370),"GET / page")
arrow(d,(570,460),(440,570),"HTML rendu",TEAL)
arrow(d,(440,650),(570,780),"fetch /api/*")
arrow(d,(1020,760),(1170,780),"délégation",PURPLE)
arrow(d,(1020,410),(1170,380),"cas d’usage",AMBER)
arrow(d,(1530,790),(1670,650),"PDO",GREEN)
arrow(d,(1670,500),(1530,450),"résultats",GREEN)
wrapped(d,"À noter : MVC identifié dans l’organisation; séparation perfectible là où l’orchestration métier ou SQL reste dans les contrôleurs.",580,1080,1320,font(20,True),MUTED)
save(im,"03-composants-mvc.png")

# 4 — use cases
im,d=canvas("04-cas-utilisation.png","04 · Cas d’utilisation — exigences fonctionnelles principales","Acteurs et périmètre synthétisés à partir du cahier des charges et des contrôleurs/vues présents.",1900,1150)
# system boundary
x1,y1,x2,y2=470,210,1610,1030
d.rounded_rectangle((x1,y1,x2,y2),radius=24,fill="#FBFCFE",outline="#8DA2B7",width=3)
d.text((x1+25,y1+18),"Système DataMining",font=font(29,True),fill=NAVY)
actors=[(120,350,"Visiteur"),(120,730,"Client"),(1700,420,"Administrateur"),(1700,820,"Opérateur système")]
for x,y,t in actors:
    d.ellipse((x+30,y,x+80,y+50),outline=INK,width=4); d.line((x+55,y+50,x+55,y+140),fill=INK,width=4); d.line((x+15,y+85,x+95,y+85),fill=INK,width=4); d.line((x+55,y+140,x+20,y+200),fill=INK,width=4); d.line((x+55,y+140,x+90,y+200),fill=INK,width=4); d.text((x,y+215),t,font=font(20,True),fill=INK)
usecases=[(600,290,"Consulter offres / docs",BLUE),(1030,290,"Vérifier disponibilité domaine",BLUE),(600,460,"Créer compte / se connecter",TEAL),(1030,460,"Gérer panier et devis",TEAL),(600,650,"Commander · paiement simulé",PURPLE),(1030,650,"Consulter services / factures",PURPLE),(600,840,"Gérer clients / services / catalogue",AMBER),(1030,840,"Factures, avoirs, audit, notifications",AMBER)]
for x,y,label,col in usecases:
    d.ellipse((x,y,x+390,y+92),fill=WHITE,outline=col,width=3); d.text((x+195,y+46),label,font=font(19,True),fill=INK,anchor="mm")
# associations
for a,b in [((215,430),(600,335)),((215,430),(1030,335)),((215,810),(600,505)),((215,810),(1030,505)),((215,810),(600,695)),((215,810),(1030,885)),((1680,510),(990,885)),((1680,510),(1410,695)),((1680,910),(990,885))]:
    d.line((*a,*b),fill=LINE,width=3)
d.text((535,1060),"Hors périmètre : paiement bancaire réel · registrar public · campagnes externes (voir sujet, section 3.2).",font=font(20,True),fill=RED)
save(im,"04-cas-utilisation.png")

# 5 — order sequence
im,d=canvas("05-sequence-commande.png","05 · Séquence — devis puis commande et facture","Le paiement est simulé. Les transactions DB, le provisioning applicatif et les effets système sont des niveaux distincts.",2000,1250)
participants=[("Client",130),("Vue checkout",460),("OrderController",800),("Commande /\nProvisionner",1160),("Facture / PDF",1510),("MariaDB",1840)]
for label,x in participants:
    d.rounded_rectangle((x-95,205,x+95,290),radius=12,fill="#EAF2FB",outline=BLUE,width=3)
    for i,line in enumerate(label.split("\n")): d.text((x,235+i*25),line,font=font(18,True),fill=NAVY,anchor="mm")
    d.line((x,290,x,1115),fill="#AAB8C7",width=2)
# message helper
msgs=[(130,460,"Ouvrir devis / checkout",BLUE),(460,800,"POST /api/orders + CSRF",TEAL),(800,1160,"Valider panier, prix et session",PURPLE),(1160,1840,"Créer commande + lignes (transaction modèle)",GREEN),(1160,1160,"Créer service(s) en base (provisionnement applicatif)",AMBER),(1160,1510,"Créer facture + déclencher génération PDF",PURPLE),(1510,1840,"Enregistrer numéro / chemin selon flux",GREEN),(800,460,"Réponse statut + montants",TEAL),(460,130,"Confirmation / facture accessible",BLUE)]
y=355
for src,dst,lab,col in msgs:
    if src==dst:
        d.line((src,y,src+180,y),fill=col,width=3); d.line((src+180,y,src+180,y+48),fill=col,width=3); d.line((src+180,y+48,src,y+48),fill=col,width=3); d.polygon([(src,y+48),(src+14,y+40),(src+14,y+56)],fill=col); d.text((src+195,y+10),lab,font=font(17),fill=INK); y+=82
    else:
        arrow(d,(src,y),(dst,y),lab,col,3); y+=76
box(d,(110,1040,980,1165),"Devis","Récapitulatif sans créer de commande; montant calculé d’après l’offre/quantité.",BLUE,"#F4F8FE",22,18)
box(d,(1050,1040,1900,1165),"Points à raconter sans surpromesse","La base peut ne pas englober toute la chaîne dans une seule transaction; statut « actif » = état applicatif si aucun test système distinct ne le prouve.",RED,"#FFF7F6",22,18)
save(im,"05-sequence-commande.png")

# 6 — ERD
im,d=canvas("06-modele-donnees.png","06 · Modèle de données — ERD du schéma livré","Relations FK visibles; les références sans contrainte sont indiquées en pointillés. Vérifier migrations 2026-12-20/22 avant figer la version finale.",2100,1450)
entities={
"clients":(90,250,430,480,"PK id · email UNIQUE\nnom, prénom, téléphone\npassword_hash · actif · rôle"),
"offres":(850,250,1190,480,"PK id (texte) · nom\ntype · description\nprix HT · période · ressources"),
"services":(1630,250,1970,480,"PK id · FK client_id\noffre_id (sans FK)\nressource JSON · statut\nrenouvellement"),
"commandes":(90,700,430,930,"PK id · FK client_id\nreference UNIQUE\ntotaux HT/TTC · statut"),
"commande_lignes":(650,700,990,930,"PK id · FK commande_id\noffre_id (sans FK)\nquantité · prix HT\noptions JSON/TEXT"),
"domaines":(850,1050,1190,1280,"PK id · FK client_id\n(nom, extension) UNIQUE\nstatut · échéance"),
"factures":(1630,700,1970,950,"PK id · FK client_id\nnumero UNIQUE\ncommande_id nullable (sans FK)\nHT/TVA/TTC · statut · pdf_path"),
"pages_recherche":(90,1050,430,1260,"PK id · label UNIQUE\nkeywords · href · actif")}
for name,(x1,y1,x2,y2,body) in entities.items(): box(d,(x1,y1,x2,y2),name,body,BLUE,"#F7FAFE",21,17)
# Use routed orthogonal connectors to keep relationship labels out of entity boxes.
def route(points, label, lx, ly, color=TEAL, dashed=False):
    for a,b in zip(points,points[1:]):
        if dashed: d.line((*a,*b),fill=color,width=3)
        else: d.line((*a,*b),fill=color,width=3)
    a,b=points[-2],points[-1]
    import math
    ang=math.atan2(b[1]-a[1],b[0]-a[0]); L=14
    d.polygon([b,(b[0]-L*math.cos(ang-.55),b[1]-L*math.sin(ang-.55)),(b[0]-L*math.cos(ang+.55),b[1]-L*math.sin(ang+.55))],fill=color)
    bb=d.textbbox((lx,ly),label,font=font(16,True)); d.rounded_rectangle((bb[0]-5,bb[1]-3,bb[2]+5,bb[3]+3),radius=5,fill=BG)
    d.text((lx,ly),label,font=font(16,True),fill=color)
route([(260,480),(260,700)],"1 → 0..* commandes",95,585)
route([(430,815),(650,815)],"1 → 1..* lignes",470,775)
route([(430,300),(520,300),(520,185),(1800,185),(1800,250)],"1 → 0..* services (FK client_id)",850,180)
route([(430,450),(500,450),(500,1020),(1020,1020),(1020,1050)],"1 → 0..* domaines (FK client_id)",560,1000)
route([(430,420),(570,420),(570,590),(1800,590),(1800,700)],"1 → 0..* factures (FK client_id)",900,565)
route([(1190,390),(1500,390),(1500,350),(1630,350)],"offre_id · référence logique, sans FK",1200,320,AMBER,True)
route([(1190,430),(1250,430),(1250,650),(820,650),(820,700)],"offre_id · sans FK",1080,625,AMBER,True)
route([(430,900),(520,900),(520,970),(1770,970),(1770,950)],"commande_id nullable · sans FK",920,940,RED,True)
d.text((90,1370),"FK/cascades selon le DDL du dépôt; les migrations peuvent faire évoluer le schéma. Cette figure représente le schéma analysé, à revalider contre le commit retenu pour le rapport.",font=font(17,True),fill=MUTED)
save(im,"06-modele-donnees.png")

# 6b — migration-added entities and relations
im,d=canvas("09-extension-schema.png","09 · Extensions du schéma — migrations livrées","Tables ajoutées par migrations datées; ce diagramme complète l’ERD métier principal et évite de confondre schéma de base avec schéma migré.",1900,1080)
box(d,(100,250,540,490),"clients","PK id\nemail UNIQUE\ncompte / identité",BLUE,"#F4F8FE",25,21)
box(d,(760,205,1250,480),"client_notifications","PK id · FK client_id\ntitle · message\ncreated_at · read_at\nindex client/date et non-lu",TEAL,"#F2FBFA",25,20)
box(d,(760,610,1250,860),"admin_audit_log","PK id\nactor · action · entity\nentity_id · details JSON\ncreated_at + index",PURPLE,"#F8F6FD",25,20)
box(d,(1400,610,1810,860),"admin_campaign_controls","PK id · campaign_id UNIQUE\nreason · status=blocked\ncreated_at · updated_at",AMBER,"#FFF9F0",22,19)
box(d,(1400,205,1810,480),"avoirs","PK id · FK facture_id\nnumero UNIQUE\nmontant HT/TTC · motif\ncreated_at",GREEN,"#F3FAF5",24,20)
box(d,(100,650,540,860),"factures","PK id\nnumero UNIQUE\nmontants / statut\nrappel_count (migration)",BLUE,"#F4F8FE",25,20)
arrow(d,(540,330),(760,330),"1 → 0..* · cascade DELETE",TEAL,3)
arrow(d,(100,760),(540,760),"facture visée",GREEN,3)
arrow(d,(540,730),(1400,350),"1 → 0..* avoirs · cascade DELETE",GREEN,3)
d.text((100,960),"Admin audit/campaign n’ont pas de FK métier; actor/entity_id sont des références textuelles. Migration facturation/avoirs ajoute aussi rappel_count et le type annuelle.",font=font(18,True),fill=MUTED)
save(im,"09-extensions-schema.png")

# 7 — state machines
im,d=canvas("07-etats-metier.png","07 · Machines à états — commande, facture, service","Statuts issus du code et du schéma; états réellement disponibles et transitions à valider sur les contrôleurs/modèles de la version retenue.",2000,1180)
def state(x,y,label,col=BLUE):
    d.rounded_rectangle((x,y,x+300,y+82),radius=35,fill=WHITE,outline=col,width=4); d.text((x+150,y+41),label,font=font(21,True),fill=INK,anchor="mm")
# order top row
for x,l,c in [(120,"panier",BLUE),(560,"créée",PURPLE),(1010,"payée*",AMBER),(1470,"provisionnée",GREEN)]: state(x,300,l,c)
for x1,x2,label,c in [(420,560,"soumission",BLUE),(860,1010,"paiement simulé",AMBER),(1310,1470,"provisionnement applicatif",GREEN)]: arrow(d,(x1,341),(x2,341),label,c,3)
# failure state
state(740,500,"échec / rollback",RED)
arrow(d,(720,382),(820,500),"erreur",RED,3)
# invoice
state(260,740,"brouillon / émise",PURPLE); state(850,740,"payée",GREEN); state(1450,740,"impayée / relance",AMBER)
arrow(d,(560,781),(850,781),"paiement simulé",GREEN,3)
arrow(d,(560,820),(1450,820),"échéance dépassée",AMBER,3)
arrow(d,(1450,760),(560,760),"règlement",GREEN,3)
# service
state(330,980,"en attente",BLUE); state(870,980,"actif",GREEN); state(1450,980,"suspendu",RED)
arrow(d,(630,1021),(870,1021),"activation",GREEN,3)
arrow(d,(1170,1021),(1450,1021),"suspension admin/impayé",RED,3)
d.text((100,1090),"* Le paiement est une simulation applicative; aucune transaction bancaire réelle. Éviter de présenter ces lignes comme un workflow exhaustif : documenter seulement les transitions effectivement implémentées.",font=font(18,True),fill=MUTED)
save(im,"07-etats-metier.png")

# 8 — activity diagram
im,d=canvas("08-activite-commande.png","08 · Activité — parcours d’achat et branches d’échec","Diagramme d’activité à utiliser comme vue du flux applicatif; ne représente pas les actions d’un registrar ou d’une banque.",1800,1250)
# swimlanes
for x1,x2,title,col in [(80,570,"Client / vue",BLUE),(620,1180,"API PHP",TEAL),(1230,1720,"Modèles / services",PURPLE)]:
 d.rounded_rectangle((x1,200,x2,1160),radius=18,fill="#FBFCFE",outline="#C4D0DC",width=2); d.text((x1+20,220),title,font=font(24,True),fill=col)
def activity(x,y,w,h,label,col=BLUE):
 d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill=WHITE,outline=col,width=3); d.text((x+w/2,y+h/2),label,font=font(18,True),fill=INK,anchor="mm")
# start/end
for x,y in [(320,280),(320,1090)]: d.ellipse((x-20,y-20,x+20,y+20),fill=NAVY)
activity(170,350,300,90,"Choisir offre, remplir panier")
activity(170,500,300,90,"Demander devis / confirmer")
activity(760,500,300,100,"Authentifier + vérifier CSRF\nvalider panier/prix")
activity(760,680,300,95,"Orchestrer création\ncommande")
activity(1290,680,370,100,"Écrire commande + lignes\n(transaction modèle)")
activity(1290,850,370,95,"Créer service(s), facture\nPDF selon disponibilité")
activity(760,1000,300,75,"Répondre statut / erreur")
arrow(d,(320,300),(320,350),color=BLUE); arrow(d,(320,440),(320,500),color=BLUE); arrow(d,(470,545),(760,545),"POST + token",BLUE)
arrow(d,(910,600),(910,680),color=TEAL); arrow(d,(1060,730),(1290,730),color=PURPLE); arrow(d,(1475,780),(1475,850),color=PURPLE)
arrow(d,(1290,900),(1060,1035),"résultat/exception",TEAL); arrow(d,(760,1035),(470,545),"erreur: afficher, conserver panier",RED,3,True); arrow(d,(760,1035),(470,1145),"succès",GREEN)
d.text((95,1185),"Transactions : commande+lignes transactionnelles au niveau modèle; vérifier la version du code avant d’affirmer atomicité de toute la chaîne.",font=font(17,True),fill=RED)
save(im,"08-activite-commande.png")

# 10 — Domain class diagram
im,d=canvas("10-classes-domaine.png","10 · Classes métier — vue objet dérivée du code et du schéma","Attributs et opérations représentatifs; les cardinalités et contraintes SQL détaillées figurent dans l’ERD.",2000,1320)
class_specs=[
 (80,240,480,485,"Client","id: int · email: string\nnom: string · actif: bool","findByEmail() · update()",BLUE),
 (820,240,1220,485,"Offre","id: string · nom: string\ntype · prixHT: decimal\npériode · ressources","findActive() · find(id)",TEAL),
 (1520,240,1920,485,"Commande","id: int · reference: string\nstatut · totalHT / totalTTC","createWithLignes() · findForClient()",PURPLE),
 (80,700,480,945,"Service","id: int · statut\nressource: JSON\nrenouvellement: date","findByClient() · update()",GREEN),
 (820,700,1220,945,"CommandeLigne","commandeId · offreId\nquantité · prixHT\noptions: JSON","persistée avec Commande",PURPLE),
 (1520,700,1920,945,"Facture","id: int · numero: string\nmontants HT / TTC\ntype · statut · échéance","nextNumero() · PDF",AMBER),
 (80,1020,480,1230,"Domaine","id: int · nom · extension\nstatut · renouvellement","check() · create()",BLUE),
 (1520,1020,1920,1230,"Avoir","id: int · numero\nmontants · factureId · motif","credit()",RED)]
for x1,y1,x2,y2,name,attrs,ops,col in class_specs:
 d.rounded_rectangle((x1,y1,x2,y2),radius=10,fill=WHITE,outline=col,width=3)
 d.rectangle((x1,y1,x2,y1+46),fill=col)
 d.text(((x1+x2)//2,y1+23),name,font=font(22,True),fill=WHITE,anchor="mm")
 d.line((x1,y1+46,x2,y1+46),fill=col,width=2)
 yy=wrapped(d,attrs,x1+14,y1+57,x2-x1-28,font(17),INK,4)
 d.line((x1,yy+3,x2,yy+3),fill="#CFD8E2",width=2)
 wrapped(d,ops,x1+14,yy+11,x2-x1-28,font(16,True),MUTED,3)
# Association paths are deliberately routed through gutters, never across class boxes.
def assoc(points,label,lx,ly,color=TEAL,dashed=False):
 for a,b in zip(points,points[1:]):
  if dashed:
   import math
   dx,dy=b[0]-a[0],b[1]-a[1]; length=max(1,math.hypot(dx,dy)); ux,uy=dx/length,dy/length; t=0
   while t<length:
    e=min(t+12,length); d.line((a[0]+ux*t,a[1]+uy*t,a[0]+ux*e,a[1]+uy*e),fill=color,width=3); t+=20
  else: d.line((*a,*b),fill=color,width=3)
 a,b=points[-2],points[-1]
 import math
 ang=math.atan2(b[1]-a[1],b[0]-a[0]); L=13
 d.polygon([b,(b[0]-L*math.cos(ang-.55),b[1]-L*math.sin(ang-.55)),(b[0]-L*math.cos(ang+.55),b[1]-L*math.sin(ang+.55))],fill=color)
 bb=d.textbbox((lx,ly),label,font=font(15,True)); d.rounded_rectangle((bb[0]-5,bb[1]-3,bb[2]+5,bb[3]+3),radius=5,fill=BG); d.text((lx,ly),label,font=font(15,True),fill=color)
assoc([(480,485),(560,540),(1440,540),(1520,485)],"Client 1 — 0..* commandes",760,510,PURPLE)
assoc([(180,485),(180,700)],"client → services",90,590,TEAL)
assoc([(1520,455),(1450,620),(1020,620),(1020,700)],"commande 1 — 1..* lignes",1130,595,PURPLE)
assoc([(80,400),(50,400),(50,990),(280,990),(280,1020)],"client → domaines",55,965,TEAL)
assoc([(1720,945),(1720,1020)],"facture 1 — 0..* avoirs",1740,970,RED)
d.text((80,1270),"Les associations sont conceptuelles; pour les contraintes effectives et références sans FK, lire l’ERD 06/09 et le DDL du commit retenu.",font=font(16,True),fill=MUTED)
save(im,"10-classes-domaine.png")

# 11 — Package view
im,d=canvas("11-packages.png","11 · Packages — dépendances et frontières applicatives","Organisation PHP native du dépôt; les assets navigateur sont séparés des templates PHP exécutés côté serveur.",2000,1120)
box(d,(90,300,450,760),"front-assets","CSS design-system/pages\nJS app/api/admin/invoices\nNavigation et interaction\n\nClient HTTP: fetch /api/*\n\nTemplates HTML historiques ne sont pas la vue serveur active.",BLUE,"#F4F8FE",25,20)
box(d,(600,230,1040,470),"back / Core","Router · Request · Response\nAuth · Security · AdminAccess\nDatabase · Model · View",TEAL,"#F2FBFA",25,20)
box(d,(600,600,1040,900),"back / Controllers","Page · Auth · Offer · Cart\nOrder · Dashboard · Service\nInvoice · Notifications\nAdmin management / invoices",PURPLE,"#F8F6FD",25,19)
box(d,(1190,230,1580,480),"back / Views","pages/*.php\npartials/header.php\npartials/footer.php\n\nHTML initial rendu côté serveur",BLUE,"#F4F8FE",25,20)
box(d,(1190,600,1580,900),"back / Models + Services","Modèles: Client, Offre, Commande, Service, Domaine, Facture, Avoir\nServices: Provisionner, PDF, notification, gateway",GREEN,"#F3FAF5",23,18)
box(d,(1690,370,1920,760),"Persistence","MariaDB / PDO\nSQL initial + migrations\nStorage PDF / backup",NAVY,"#F3F6F9",23,19)
arrow(d,(450,430),(600,380),"HTTP routes",BLUE)
arrow(d,(600,420),(450,620),"HTML / JSON",TEAL)
arrow(d,(820,470),(820,600),"dispatch",TEAL)
arrow(d,(1040,340),(1190,340),"render",BLUE)
arrow(d,(1040,760),(1190,760),"uses",GREEN)
arrow(d,(1580,760),(1690,650),"PDO / fs",GREEN)
d.text((90,1010),"Sens principal : navigateur → routes → contrôleur → modèle/service → base; les templates PHP sont choisis par liste autorisée dans PageController.",font=font(19,True),fill=MUTED)
save(im,"11-packages.png")

print(f"Generated {len(list(OUT.glob('*.png')))} PNG diagrams in {OUT}")
