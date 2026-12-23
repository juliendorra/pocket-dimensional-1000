#ifdef PD_CROSS
#import "AppKitTypes.h"
#else
#import <Cocoa/Cocoa.h>
#endif
#include "Embedded.h"

#define T(frText,enText) (fr ? @frText : @enText)
#define IS(code) [status isEqualToString:@code]

static NSString *resource(NSString *file) {
    return [[[NSBundle mainBundle] resourcePath] stringByAppendingPathComponent:file];
}
static BOOL exists(NSString *path) {
    return [[NSFileManager defaultManager] isExecutableFileAtPath:path];
}
static NSString *run(NSString *path, NSArray *args, BOOL *ok) {
    NSTask *task = [[NSTask alloc] init];
    NSPipe *pipe = [NSPipe pipe];
    [task setExecutableURL:[NSURL fileURLWithPath:path]];
    [task setArguments:args];
    [task setStandardOutput:pipe];
    [task setStandardError:[NSFileHandle fileHandleWithNullDevice]];
    *ok = NO;
    if (![task launchAndReturnError:NULL]) return @"";
    NSData *data = [[pipe fileHandleForReading] readDataToEndOfFile];
    [task waitUntilExit];
    *ok = ([task terminationStatus] == 0);
    NSString *s = [[NSString alloc] initWithData:data encoding:4];
    return [s stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
}
static NSString *pythonPath(void) {
    for (NSString *p in @[@"/opt/homebrew/bin/python3", @"/usr/local/bin/python3",
                         @"/Library/Frameworks/Python.framework/Versions/Current/bin/python3"])
        if (exists(p)) return p;
    BOOL ok;
    run(@"/usr/bin/xcode-select", @[@"-p"], &ok);
    return ok && exists(@"/usr/bin/python3") ? @"/usr/bin/python3" : nil;
}

@interface Launcher : NSObject <NSApplicationDelegate,NSWindowDelegate> {
    NSWindow *window;
    NSView *body;
    NSTextField *tag, *title, *intro, *heading, *help, *state, *message, *notice;
    NSButton *web, *scan, *load, *lang, *guide, *disk;
    NSProgressIndicator *spinner;
    NSString *status;
    BOOL fr, busy, webError;
}
@end

@implementation Launcher
- (NSTextField *)label:(NSRect)box size:(double)n bold:(BOOL)bold {
    NSTextField *v=[NSTextField wrappingLabelWithString:@""];
    [v setFrame:box];
    [v setFont:bold?[NSFont boldSystemFontOfSize:n]:[NSFont systemFontOfSize:n]];
    [body addSubview:v];
    return v;
}
- (NSButton *)button:(NSRect)box action:(SEL)action {
    NSButton *v=[NSButton buttonWithTitle:@"" target:self action:action];
    [v setFrame:box];
    [body addSubview:v];
    return v;
}
- (void)applicationDidFinishLaunching:(NSNotification *)note {
    fr=[[[NSLocale preferredLanguages] firstObject] hasPrefix:@"fr"];
    window=[[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,594,558)
                                    styleMask:7 backing:2 defer:NO];
    [window setTitle:@"Pocket Dimensional 1000"];
    [window setDelegate:self];
    [window setReleasedWhenClosed:NO];
    body=[window contentView];
    NSImageView *icon=[[NSImageView alloc] initWithFrame:NSMakeRect(24,464,71,71)];
    [icon setImage:[[NSApplication sharedApplication] applicationIconImage]];
    [icon setImageScaling:3];
    [body addSubview:icon];
    tag=[self label:NSMakeRect(108,507,340,19) size:12 bold:YES];
    [tag setTextColor:[NSColor secondaryLabelColor]];
    [tag setStringValue:@"211646   /   856015     •     RC1"];
    title=[self label:NSMakeRect(106,463,380,43) size:27 bold:YES];
    lang=[self button:NSMakeRect(500,491,64,33) action:@selector(language:)];
    intro=[self label:NSMakeRect(32,406,530,51) size:14 bold:NO];
    web=[self button:NSMakeRect(26,361,280,40) action:@selector(openWeb:)];
    [web setKeyEquivalent:@"\r"];
    guide=[self button:NSMakeRect(312,361,255,40) action:@selector(openGuide:)];
    {
        NSBox *line=[[NSBox alloc] initWithFrame:NSMakeRect(32,345,530,1)];
        [line setBoxType:2]; [body addSubview:line];
    }
    heading=[self label:NSMakeRect(32,299,520,30) size:19 bold:YES];
    help=[self label:NSMakeRect(32,239,530,62) size:13 bold:NO];
    scan=[self button:NSMakeRect(26,196,160,40) action:@selector(scan:)];
    disk=[self button:NSMakeRect(184,196,179,40) action:@selector(openDisk:)];
    load=[self button:NSMakeRect(365,196,202,40) action:@selector(load:)];
    spinner=[[NSProgressIndicator alloc] initWithFrame:NSMakeRect(539,161,20,20)];
    [spinner setStyle:1]; [spinner setDisplayedWhenStopped:NO]; [body addSubview:spinner];
    state=[self label:NSMakeRect(32,151,500,31) size:15 bold:YES];
    message=[self label:NSMakeRect(32,72,530,77) size:13 bold:NO];
    notice=[self label:NSMakeRect(32,12,530,54) size:12 bold:YES];
    [notice setTextColor:[NSColor secondaryLabelColor]];
    status=@"IDLE"; [self refresh];
    [window center]; [window makeKeyAndOrderFront:nil];
    [[NSApplication sharedApplication] activateIgnoringOtherApps:YES];
}
- (void)refresh {
    [lang setTitle:fr?@"EN":@"FR"];
    [title setStringValue:T("Changer de jeu","Switch games")];
    [intro setStringValue:webError?T("Installez Chrome ou Edge pour ouvrir la page WebUSB hors ligne.","Install Chrome or Edge to open the offline WebUSB page."):
     T("Déjà installé ? Relâchez POWER, puis appuyez sur le déclencheur dans les deux secondes. À READY, ouvrez WebUSB. Aucune carte SD requise.",
       "Already installed? Release POWER, then tap SHUTTER within two seconds. At READY open WebUSB. No SD card required.")];
    [web setTitle:T("Ouvrir WebUSB hors ligne","Open offline WebUSB")];
    [guide setTitle:T("Notice technique (EN)","Read the guide")];
    [heading setStringValue:T("Première installation uniquement","First installation only")];
    [help setStringValue:T("Sur le logiciel d’origine, branchez une seule caméra chargée avec sa carte FAT32 sauvegardée. Démontez les volumes sans éjecter la caméra. Gardez le câble branché.",
      "For stock firmware, connect one charged camera with a backed-up FAT32 card. Unmount its volumes without ejecting the device. Keep power connected.")];
    [scan setTitle:T("Vérifier la caméra","Check camera")];
    [disk setTitle:T("Utilitaire de disque","Disk Utility")];
    [load setTitle:T("Charger en RAM…","Load into RAM…")];
    [web setEnabled:!busy]; [scan setEnabled:!busy]; [disk setEnabled:!busy];
    [load setEnabled:!busy && (IS("READY") || IS("MANUAL"))];
    if(busy) [spinner startAnimation:nil]; else [spinner stopAnimation:nil];
    [notice setStringValue:T("BACK à STOCK OK annule sans écrire. PRINT puis le déclencheur installe la récupération en mémoire flash. Une coupure peut rendre la caméra inutilisable.",
       "BACK at STOCK OK cancels without writing. PRINT then SHUTTER installs recovery in flash. A power cut can permanently disable the camera.")];
    NSString *h, *m;
    if(IS("IDLE")){
        h=T("En attente","Waiting for a camera");
        m=T("Vérifiez la caméra avant le premier chargement. Si l’écran affiche READY, utilisez WebUSB directement.",
            "Check the camera before your first RAM launch. If the screen already says READY, go straight to WebUSB.");
    } else if(IS("CHECK")){
        h=T("Vérification en cours…","Checking camera…");
        m=T("Vérification des fichiers et du mode USB, sans transfert.","Verifying the kit and reading USB mode. No transfer.");
    } else if(IS("LOAD")){
        h=T("Autorisation et transfert en RAM…","Authorizing and loading RAM…");
        m=T("Acceptez la demande de macOS. Ne débranchez pas la caméra. Attendez la vérification du programme en RAM.",
            "Approve the macOS prompt. Keep the camera connected while the RAM build is verified.");
    } else if(IS("RAM_OK")){
        h=T("Programme en RAM vérifié","RAM installer verified");
        m=T("Consultez la caméra. Seul INSTALLED confirme l’écriture. Éteignez alors avec POWER 3 s, retirez la carte une fois la caméra éteinte, puis rallumez. Attendez READY avant d’ouvrir WebUSB.",
            "Check the camera. Only INSTALLED confirms recovery was written. Then hold POWER for 3 seconds, remove the card after shutdown and restart. Wait for READY before opening WebUSB.");
    } else if(IS("READY") || IS("MANUAL")){
        h=T("Stockage USB détecté  ·  0219:3280","Storage detected  ·  0219:3280");
        m=IS("MANUAL")?T("Vérifiez vous-même que tous les volumes de la carte sont démontés. Le Mac ne peut pas confirmer leur état.",
        "Check that every card volume is unmounted in Disk Utility. The app could not confirm their state."):
        T("Aucun volume monté détecté. Vérifiez le modèle 211646 et vos sauvegardes avant de charger le programme temporaire.",
        "No mounted card volumes detected. Verify the 211646 model and backups before loading the temporary installer.");
    } else if(IS("MOUNTED")){
        h=T("La carte est encore montée","Card still mounted");
        m=T("Dans Utilitaire de disque, démontez uniquement les volumes de la caméra. Ne formatez rien. Cliquez ensuite sur Vérifier la caméra.",
            "In Disk Utility unmount only the camera card volumes. Do not format anything. Then check the camera again.");
    } else if(IS("CHECK_SCREEN") || IS("UNCONFIRMED")){
        h=IS("CHECK_SCREEN")?T("Mode USB  ·  1908:3319","USB mode  ·  1908:3319"):T("Transfert non confirmé","Transfer unconfirmed");
        m=T("Lisez l’écran. READY avec 51BD03ACC6AEC954 permet WebUSB. En cas d’erreur d’écriture, gardez la caméra alimentée. Ne relancez pas le transfert.",
            "Check the screen. READY with 51BD03ACC6AEC954 allows WebUSB. If a write error appears, keep power connected. Do not repeat the transfer.");
    } else if(IS("WEBCAM")){
        h=T("Mode webcam  ·  1908:3282","Webcam mode  ·  1908:3282");
        m=T("La caméra d’origine a besoin d’une carte FAT32 compatible. Éteignez-la avant d’insérer ou de retirer la carte.",
            "Stock firmware needs a compatible FAT32 card. Turn off the camera before inserting or removing a card.");
    } else if(IS("ABSENT") || IS("MULTIPLE") || IS("WRONG")){
        h=IS("ABSENT")?T("Caméra introuvable","Camera not found"):T("Vérifiez le périphérique","Check the device");
        m=T("Branchez uniquement la caméra 211646. Vérifiez le câble de données, l’alimentation et l’autorisation des accessoires USB.",
            "Connect just one 211646 camera. Check the data cable, power and USB accessory permission.");
    } else if(IS("PYTHON") || IS("LIBUSB")){
        h=IS("PYTHON")?T("Python 3.9 ou plus récent requis","Python 3.9 or later required"):T("libusb requis","libusb required");
        m=T("Le premier chargement utilise Python 3 et libusb de Homebrew, comme le lanceur précédent. WebUSB reste disponible sans ces outils.",
            "The first launch uses Python 3 and Homebrew libusb, as in the original launcher. Offline WebUSB works without either.");
    } else if(IS("CANCELLED")){
        h=T("Autorisation annulée","Authorization cancelled");
        m=T("Vérifiez à nouveau la caméra pour réessayer.","Check the camera again to retry.");
    } else {
        h=T("Vérification impossible","Check failed");
        m=T("Vérifiez Python, les autorisations USB et les fichiers de l’application. Aucun nouveau transfert ne sera lancé.",
            "Check Python, USB permissions and application files. A new transfer is blocked.");
    }
    [state setStringValue:h];[message setStringValue:m];
}
- (void)language:(id)sender {fr=!fr;[self refresh];}
- (void)openWeb:(id)sender {
    BOOL ok=NO;
    for (NSString *browser in @[@"com.google.Chrome",@"com.microsoft.edgemac"]) {
        run(@"/usr/bin/open",@[@"-b",browser,resource(@"PD1000-Update.html")],&ok);
        if(ok) break;
    }
    webError=!ok;[self refresh];
}
- (void)openGuide:(id)sender {BOOL ok;run(@"/usr/bin/open",@[resource(@"RC1.pdf")],&ok);}
- (void)openDisk:(id)sender {BOOL ok;run(@"/usr/bin/open",@[@"-b",@"com.apple.DiskUtility"],&ok);}
- (void)finish:(NSString *)result {status=[result copy]; busy=NO;[self refresh];}
- (void)worker:(NSString *)action {
    @autoreleasepool {
        NSString *python=pythonPath(), *result=@"PYTHON";
        if(python){
            BOOL ok=NO;
            NSString *source=[NSString stringWithUTF8String:bridge_source];
            result=run(python,@[@"-I",@"-B",@"-S",@"-c",source,action,resource(@"Kit.zip"),source],&ok);
            if(!ok || ![result length])
                result=[action isEqualToString:@"load"]?@"UNCONFIRMED":@"CHECK_FAILED";
        }
        [self performSelectorOnMainThread:@selector(finish:) withObject:result waitUntilDone:NO];
    }
}
- (void)start:(NSString *)action {
    if(busy)return;
    busy=YES;status=[action isEqualToString:@"load"]?@"LOAD":@"CHECK";
    [self refresh];
    [self performSelectorInBackground:@selector(worker:) withObject:action];
}
- (void)scan:(id)sender {[self start:@"check"];}
- (void)load:(id)sender {
    if(busy || !(IS("READY") || IS("MANUAL")))return;
    NSAlert *a=[[NSAlert alloc]init];
    [a setMessageText:T("Charger le programme en RAM ?","Load the temporary installer?")];
    [a setInformativeText:T("Vérifiez le modèle 211646, les deux sauvegardes identiques de la mémoire flash et la carte FAT32 sauvegardée et démontée. Le Mac n’autorise aucune écriture permanente. La confirmation sur la caméra peut rendre l’appareil inutilisable.",
      "Confirm model 211646, two matching flash backups and a backed-up, unmounted FAT32 card. This Mac action only loads RAM. Confirming on the camera later can permanently disable it.")];
    [a addButtonWithTitle:T("Annuler","Cancel")];
    [a addButtonWithTitle:T("Charger en RAM","Load into RAM")];
    if([a runModal]==1001)[self start:@"load"];
}
- (BOOL)windowShouldClose:(id)sender { return !busy; }
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication *)sender {return busy?0:1;}
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)sender {return YES;}
@end

int main(void) {
    @autoreleasepool {
        NSApplication *app=[NSApplication sharedApplication];
        [app setActivationPolicy:0];
        __attribute__((objc_precise_lifetime)) Launcher *delegate=[[Launcher alloc] init];
        [app setDelegate:delegate];
        [app activateIgnoringOtherApps:YES];
        [app run];
    }
    return 0;
}
