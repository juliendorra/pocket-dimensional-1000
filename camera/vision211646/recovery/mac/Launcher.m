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
@interface Launcher : NSObject <NSApplicationDelegate,NSWindowDelegate> {
    NSWindow *window;
    NSView *body;
    NSTextField *tag, *title, *intro, *state, *message, *notice;
    NSButton *web, *primary, *lang, *guide;
    NSProgressIndicator *spinner;
    NSString *status, *diagnostic;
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
    window=[[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,570,432)
                                    styleMask:7 backing:2 defer:NO];
    [window setTitle:@"Pocket Dimensional 1000"];
    [window setDelegate:self];
    [window setReleasedWhenClosed:NO];
    body=[window contentView];
    NSImageView *icon=[[NSImageView alloc] initWithFrame:NSMakeRect(24,337,68,68)];
    [icon setImage:[[NSApplication sharedApplication] applicationIconImage]];
    [icon setImageScaling:3]; [body addSubview:icon];
    tag=[self label:NSMakeRect(105,378,350,21) size:12 bold:YES];
    [tag setTextColor:[NSColor secondaryLabelColor]];
    [tag setStringValue:@"211646   /   856015    •    RC1    •    Mac 1.5"];
    title=[self label:NSMakeRect(103,331,370,42) size:26 bold:YES];
    lang=[self button:NSMakeRect(477,364,63,34) action:@selector(language:)];
    intro=[self label:NSMakeRect(32,272,506,57) size:14 bold:NO];
    state=[self label:NSMakeRect(32,230,478,32) size:18 bold:YES];
    spinner=[[NSProgressIndicator alloc] initWithFrame:NSMakeRect(516,239,20,20)];
    [spinner setStyle:1]; [spinner setDisplayedWhenStopped:NO]; [body addSubview:spinner];
    message=[self label:NSMakeRect(32,168,506,62) size:14 bold:NO];
    primary=[self button:NSMakeRect(26,121,518,43) action:@selector(proceed:)];
    notice=[self label:NSMakeRect(32,51,506,63) size:12 bold:YES];
    [notice setTextColor:[NSColor secondaryLabelColor]];
    guide=[self button:NSMakeRect(26,13,233,34) action:@selector(openGuide:)];
    web=[self button:NSMakeRect(268,13,276,34) action:@selector(openWeb:)];
    [window center]; [window makeKeyAndOrderFront:nil];
    [[NSApplication sharedApplication] activateIgnoringOtherApps:YES];
    [self start:@"check"];
}
- (BOOL)canUseTerminal {
    return IS("USB_DENIED") || IS("USB_BUSY") || IS("USB_FAILED") || IS("USB_MISSING");
}
- (void)refresh {
    [lang setTitle:fr?@"EN":@"FR"];
    [title setStringValue:T("Première installation","First installation")];
    [intro setStringValue:T("Caméra d’origine éteinte, insérez une carte FAT32 sauvegardée. Branchez uniquement cette caméra au Mac et allumez-la.",
        "With the stock camera off, insert a backed-up FAT32 card. Connect only this camera to your Mac and turn it on.")];
    [guide setTitle:[self canUseTerminal]?T("Essayer via Terminal…","Try via Terminal…"):T("Notice (EN)","Read the guide")];
    [guide setEnabled:!busy];
    [web setTitle:T("Jeux et mises à jour · WebUSB","Games and updates · WebUSB")];
    [primary setTitle:T("Vérifier à nouveau","Check again")];
    [primary setEnabled:!busy && !IS("RAM_OK") && !IS("UNCONFIRMED") && !IS("TERMINAL")];
    [web setEnabled:!busy && !IS("UNCONFIRMED") && !IS("TERMINAL")];
    if(busy) [spinner startAnimation:nil]; else [spinner stopAnimation:nil];
    [notice setStringValue:T("Le Mac charge le programme temporaire. Sur la caméra, BACK à STOCK OK annule sans écrire. PRINT puis le déclencheur remplace le logiciel d’origine. Une coupure peut rendre la caméra inutilisable.",
       "The Mac loads a temporary installer. At STOCK OK, press BACK to cancel without writing. PRINT then SHUTTER replaces the stock application. A power cut can permanently disable the camera.")];
    NSString *h, *m;
    if(IS("CHECK")){
        h=T("Vérification de la caméra…","Checking camera…");
        m=T("Lecture du mode USB et de l’état de la carte.","Reading USB mode and card status.");
        [primary setTitle:h];
    } else if(IS("LOAD")){
        h=T("Chargement en RAM…","Loading into RAM…");
        m=T("Autorisez l’accès dans macOS. Laissez le câble branché et les touches relâchées.",
            "Approve access in macOS. Keep the cable connected and leave the buttons released.");
        [primary setTitle:h];
    } else if(IS("RAM_OK")){
        h=T("Programme en RAM vérifié","RAM installer verified");
        m=T("Suivez les indications de la caméra. Seul INSTALLED confirme l’installation. Éteignez ensuite la caméra, retirez la carte et redémarrez pour accéder à READY.",
            "Follow the camera screen. Only INSTALLED confirms installation. Then power off, remove the card and restart to reach READY.");
        [primary setTitle:T("Consultez la caméra","Check the camera screen")];
    } else if(IS("READY") || IS("MOUNTED")){
        h=IS("READY")?T("Carte démontée · caméra prête","Card unmounted · camera ready"):
            T("Carte montée · caméra prête","Card mounted · camera ready");
        m=IS("READY")?T("La caméra reste connectée par USB. Vous pouvez charger le programme temporaire.",
            "The camera stays connected over USB. You can load the temporary installer."):
            T("Fermez les fichiers de la carte. L’app la démontera automatiquement avant le transfert, sans éjecter la caméra.",
            "Close any files on the card. The app will unmount it before the transfer and keep the camera connected.");
        [primary setTitle:T("Charger en RAM…","Load into RAM…")];
    } else if(IS("LOADER_FAILED")){
        h=T("Chargeur USB sans réponse","USB loader did not respond");
        m=T("Le chargeur USB ne répond pas. Le chargement en RAM n’a pas été vérifié. Consultez l’écran avant de réessayer.",
            "The USB loader did not become available. RAM loading was not verified. Check the camera screen before retrying.");
    } else if(IS("BUSY")){
        h=T("Carte encore montée","Card still mounted");
        m=T("Fermez les fichiers et les fenêtres du Finder qui utilisent la carte, puis vérifiez à nouveau. Aucun transfert.",
            "Close files and Finder windows using the card, then check again. No transfer started.");
    } else if(IS("MANUAL")){
        h=T("Caméra détectée · volume à vérifier","Camera found · check the volume");
        m=T("Dans Utilitaire de disque, démontez uniquement les volumes de la caméra, sans l’éjecter. S’ils sont déjà démontés, passez au chargement.",
            "In Disk Utility, unmount only the camera volumes without ejecting the device. If already unmounted, continue to the RAM load.");
        [primary setTitle:T("Volumes démontés · Charger en RAM…","Volumes unmounted · Load into RAM…")];
    } else if(IS("MANUAL_MOUNTED")){
        h=T("Carte encore montée","Card still mounted");
        m=T("Démontage automatique indisponible. Dans Utilitaire de disque, démontez uniquement les volumes de la caméra sans l’éjecter. Vérifiez à nouveau.",
            "Automatic unmount unavailable. In Disk Utility, unmount only the camera volumes without ejecting the device. Then check again.");
    } else if(IS("UNKNOWN_DISK") || IS("AMBIGUOUS") || IS("CHANGED")){
        h=IS("CHANGED")?T("Connexion modifiée","Connection changed"):
            IS("AMBIGUOUS")?T("Plusieurs disques pour la caméra","Multiple disks on the camera"):
            T("Lecture USB impossible","USB registry unavailable");
        m=T("Aucun transfert. Gardez une seule caméra branchée et vérifiez à nouveau.",
            "No transfer. Leave just one camera connected and check again.");
    } else if(IS("CHECK_SCREEN")){
        h=T("Jeu ou programme USB détecté","Game or USB program detected");
        m=T("Si un jeu PD1000 ou READY apparaît, ouvrez WebUSB. Si un autre programme est actif, suivez les indications de la caméra.",
            "If you see a PD1000 game or READY, open WebUSB. For another program, follow the camera screen.");
    } else if(IS("UNCONFIRMED") || IS("VERIFY_FAILED")){
        h=IS("VERIFY_FAILED")?T("Échec de la relecture RAM","RAM readback failed"):T("Chargement non confirmé","RAM launch unconfirmed");
        m=T("Lisez l’écran de la caméra. Ne relancez pas le transfert si le programme est actif. En cas d’erreur d’écriture, gardez la caméra alimentée.",
            "Read the camera screen. Do not retry if the installer is running. Keep power connected after a write error.");
        if(IS("UNCONFIRMED")) [primary setTitle:T("Consultez la caméra","Check the camera screen")];
    } else if(IS("WEBCAM")){
        h=T("Mode webcam","Webcam mode");
        m=T("Éteignez la caméra et insérez une carte FAT32 compatible sauvegardée avant de la rallumer.",
            "Power off and insert a compatible backed-up FAT32 card before restarting.");
    } else if(IS("TERMINAL")){
        h=T("Poursuivez dans Terminal","Continue in Terminal");
        m=T("Lisez les indications dans Terminal. Aucune autre tentative ne sera lancée par cette fenêtre.",
            "Follow the prompts in Terminal. This window will not start another transfer.");
        [primary setTitle:h];
    } else if([self canUseTerminal]){
        h=IS("USB_DENIED")?T("Accès USB refusé","USB access denied"):
            IS("USB_BUSY")?T("Interface USB occupée","USB interface busy"):
            IS("USB_MISSING")?T("Caméra absente de libusb","Camera missing from libusb"):
            T("Connexion USB interrompue","USB connection interrupted");
        m=T("Si la caméra affiche toujours l’écran USB d’origine, essayez via Terminal. Sinon, consultez la caméra avant toute autre tentative.",
            "If the camera still shows the stock USB screen, try Terminal. Otherwise check the camera before retrying.");
    } else if(IS("ABSENT") || IS("MULTIPLE") || IS("WRONG")){
        h=IS("ABSENT")?T("Caméra introuvable","Camera not found"):
            IS("MULTIPLE")?T("Plusieurs appareils détectés","Multiple devices detected"):
            T("Caméra non reconnue","Camera not recognized");
        m=T("Branchez uniquement la caméra 211646. Vérifiez le câble de données, l’alimentation et l’autorisation des accessoires USB.",
            "Connect just one 211646 camera. Check the data cable, power and USB accessory permission.");
    } else if(IS("CANCELLED") || IS("AUTH")){
        h=T("Autorisation non accordée","Authorization not granted");
        m=T("Vérifiez à nouveau la caméra pour réessayer.","Check the camera again to retry.");
    } else {
        h=IS("LIBUSB")?T("Bibliothèque USB indisponible","USB library unavailable"):T("Échec de la vérification de l’app","App check failed");
        m=T("Décompressez à nouveau l’app complète. Python et libusb sont inclus. Aucun transfert lancé.",
            "Unzip a fresh copy of the complete app. Python and libusb are included. No transfer started.");
    }
    if([diagnostic length]) [intro setStringValue:diagnostic];
    if(webError) m=T("Ouvrez WebUSB dans Chrome ou Edge.","Open WebUSB in Chrome or Edge.");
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
- (void)openGuide:(id)sender {
    BOOL ok;
    if([self canUseTerminal]){
        run(@"/usr/bin/open",@[@"-b",@"com.apple.Terminal",resource(@"Terminal.command")],&ok);
        if(ok){status=@"TERMINAL"; diagnostic=nil;}
        else diagnostic=T("Ouverture de Terminal impossible.","Could not open Terminal.");
        [self refresh];
    } else run(@"/usr/bin/open",@[resource(@"RC1.pdf")],&ok);
}
- (void)finish:(NSString *)result {
    NSArray *parts=[result componentsSeparatedByString:@"|"];
    status=[[parts firstObject] copy];
    diagnostic=[[parts lastObject] isEqualToString:status]?nil:[[parts lastObject] copy];
    busy=NO;[self refresh];
}
- (void)worker:(NSString *)action {
    @autoreleasepool {
        NSString *python=resource(@"Runtime/bin/python3.12"), *result=@"CHECK_FAILED";
        if(python){
            BOOL ok=NO;
            NSString *source=[NSString stringWithUTF8String:bridge_source];
            result=run(python,@[@"-I",@"-B",@"-S",@"-c",source,action,resource(@"Kit.zip"),source],&ok);
            if(!ok || ![result length])
                result=![action isEqualToString:@"check"]?@"UNCONFIRMED":@"CHECK_FAILED";
        }
        [self performSelectorOnMainThread:@selector(finish:) withObject:result waitUntilDone:NO];
    }
}
- (void)start:(NSString *)action {
    if(busy)return;
    diagnostic=nil;webError=NO;busy=YES;status=[action isEqualToString:@"check"]?@"CHECK":@"LOAD";
    [self refresh];
    [self performSelectorInBackground:@selector(worker:) withObject:action];
}
- (void)proceed:(id)sender {
    if(busy || IS("RAM_OK") || IS("UNCONFIRMED"))return;
    BOOL manual=IS("MANUAL");
    if(!(IS("READY") || IS("MOUNTED") || manual)){[self start:@"check"];return;}
    NSAlert *a=[[NSAlert alloc]init];
    [a setMessageText:T("Charger le programme en RAM ?","Load the temporary installer?")];
    if(manual){
        [a setInformativeText:T("Confirmez que les volumes de la caméra 211646 sont démontés. En cas de doute, annulez. L’app ne démontera aucun disque. Vérifiez la batterie et les deux sauvegardes avant de continuer.",
            "Confirm that the 211646 camera volumes are unmounted. If unsure, cancel. The app will not unmount any disk. Check the battery and both backups before continuing.")];
    } else [a setInformativeText:T("Vérifiez le modèle 211646, la batterie chargée et les deux sauvegardes identiques de la mémoire flash. Fermez les fichiers de la carte. L’app la démontera si nécessaire. L’installation permanente exige une confirmation sur la caméra.",
      "Verify the 211646 model, full battery and two matching flash backups. Close files on the card. The app will unmount it if needed. Permanent installation requires confirmation on the camera.")];
    [a addButtonWithTitle:T("Annuler","Cancel")];
    [a addButtonWithTitle:manual?T("Je confirme · Charger","Confirm and load"):T("Charger en RAM","Load into RAM")];
    if([a runModal]==1001)[self start:manual?@"manual":@"load"];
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
