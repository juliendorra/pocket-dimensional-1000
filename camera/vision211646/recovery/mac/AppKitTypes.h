// Minimal declarations for cross-linking this app. Native builds import Cocoa.
#include <stddef.h>
#if defined(__arm64__)
typedef _Bool BOOL;
#else
typedef signed char BOOL;
#endif
#define YES ((BOOL)1)
#define NO ((BOOL)0)
#define nil ((id)0)
typedef unsigned long NSUInteger, NSApplicationTerminateReply;
typedef long NSInteger;
typedef struct { double x, y, width, height; } NSRect;
#define NSMakeRect(a,b,c,d) ((NSRect){a,b,c,d})
@class NSArray, NSString, NSData, NSCharacterSet, NSNotification;
@protocol NSApplicationDelegate @end
@protocol NSWindowDelegate @end
__attribute__((objc_root_class))
// Both supported 64-bit Objective-C runtimes reserve the first word for
// isa. ARC assumes NSObject's layout is fixed when addressing subclass ivars.
@interface NSObject {
    @private Class isa;
}
+(instancetype)alloc;
-(instancetype)init;
-(id)copy;
-(void)performSelectorInBackground:(SEL)a withObject:(id)b;
-(void)performSelectorOnMainThread:(SEL)a withObject:(id)b waitUntilDone:(BOOL)c;
@end
@interface NSString:NSObject
+(instancetype)stringWithUTF8String:(const char*)s;
-(instancetype)initWithData:(NSData*)data encoding:(NSUInteger)e;
-(NSString*)stringByTrimmingCharactersInSet:(NSCharacterSet*)c;
-(NSString*)stringByAppendingPathComponent:(NSString*)p;
-(NSArray*)componentsSeparatedByString:(NSString*)sep;
-(BOOL)hasPrefix:(NSString*)s;
-(BOOL)isEqualToString:(NSString*)s;
-(NSUInteger)length;
@end
@interface NSArray:NSObject
+(instancetype)arrayWithObjects:(const id [])a count:(NSUInteger)n;
-(NSUInteger)countByEnumeratingWithState:(void*)s objects:(id __unsafe_unretained *)o count:(NSUInteger)n;
-(id)firstObject;
-(id)lastObject;
@end
@interface NSBundle:NSObject
+(instancetype)mainBundle;
-(NSString*)resourcePath;
@end
@interface NSFileManager:NSObject
+(instancetype)defaultManager;
-(BOOL)isExecutableFileAtPath:(NSString*)p;
@end
@interface NSCharacterSet:NSObject
+(instancetype)whitespaceAndNewlineCharacterSet;
@end
@interface NSURL:NSObject
+(instancetype)fileURLWithPath:(NSString*)p;
@end
@interface NSLocale:NSObject
+(NSArray*)preferredLanguages;
@end
@interface NSFileHandle:NSObject
+(instancetype)fileHandleWithNullDevice;
-(NSData*)readDataToEndOfFile;
@end
@interface NSPipe:NSObject
+(instancetype)pipe;
-(NSFileHandle*)fileHandleForReading;
@end
@interface NSTask:NSObject
-(void)setExecutableURL:(NSURL*)url;
-(void)setArguments:(NSArray*)args;
-(void)setStandardError:(id)e;
-(void)setStandardOutput:(id)o;
-(BOOL)launchAndReturnError:(id*)err;
-(void)waitUntilExit;
-(int)terminationStatus;
@end
@interface NSApplication:NSObject
+(instancetype)sharedApplication;
-(BOOL)setActivationPolicy:(NSInteger)p;
-(void)setDelegate:(id)d;
-(void)activateIgnoringOtherApps:(BOOL)v;
-(id)applicationIconImage;
-(void)run;
@end
@interface NSView:NSObject
-(instancetype)initWithFrame:(NSRect)f;
-(void)setFrame:(NSRect)f;
-(void)addSubview:(NSView*)v;
@end
@interface NSWindow:NSObject
-(instancetype)initWithContentRect:(NSRect)r styleMask:(NSUInteger)s backing:(NSUInteger)b defer:(BOOL)d;
-(void)setTitle:(NSString*)t;
-(void)setReleasedWhenClosed:(BOOL)v;
-(void)setDelegate:(id)d;
-(NSView*)contentView;
-(void)center;
-(void)makeKeyAndOrderFront:(id)s;
@end
@interface NSFont:NSObject
+(instancetype)boldSystemFontOfSize:(double)n;
+(instancetype)systemFontOfSize:(double)n;
@end
@interface NSColor:NSObject
+(instancetype)secondaryLabelColor;
@end
@interface NSTextField:NSView
+(instancetype)wrappingLabelWithString:(NSString*)s;
-(void)setFont:(NSFont*)f;
-(void)setTextColor:(NSColor*)c;
-(void)setStringValue:(NSString*)s;
@end
@interface NSButton:NSView
+(instancetype)buttonWithTitle:(NSString*)t target:(id)x action:(SEL)a;
-(void)setTitle:(NSString*)t;
-(void)setEnabled:(BOOL)v;
-(void)setKeyEquivalent:(NSString*)k;
@end
@interface NSImageView:NSView
-(void)setImage:(id)i;
-(void)setImageScaling:(NSUInteger)n;
@end
@interface NSProgressIndicator:NSView
-(void)setStyle:(NSUInteger)s;
-(void)setDisplayedWhenStopped:(BOOL)v;
-(void)startAnimation:(id)s;
-(void)stopAnimation:(id)s;
@end
@interface NSBox:NSView
-(void)setBoxType:(NSUInteger)b;
@end
@interface NSAlert:NSObject
-(void)setMessageText:(NSString*)m;
-(void)setInformativeText:(NSString*)s;
-(NSButton*)addButtonWithTitle:(NSString*)t;
-(NSInteger)runModal;
@end
