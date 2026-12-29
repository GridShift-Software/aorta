using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

[assembly: AssemblyTitle("Aorta Setup")]
[assembly: AssemblyProduct("Aorta")]
[assembly: AssemblyCompany("GridShift-Software")]
[assembly: AssemblyVersion(AortaSetup.Build.Version)]
[assembly: DefaultDllImportSearchPaths(DllImportSearchPath.System32)]

namespace AortaSetup
{
    internal enum Operation { Install, Update, Repair, Remove }

    internal static class Package
    {
        internal static readonly string Root = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Aorta");
        internal static readonly string Editor = Path.Combine(Root, "bin", "aorta.exe");

        [DllImport("msi.dll", CharSet=CharSet.Unicode)]
        static extern int MsiEnumRelatedProducts(string family, int reserved, int index, StringBuilder product);
        [DllImport("msi.dll", CharSet=CharSet.Unicode)]
        static extern int MsiGetProductInfo(string product, string key, StringBuilder value, ref int size);
        [DllImport("msi.dll", CharSet=CharSet.Unicode)]
        static extern int MsiInstallProduct(string path, string properties);
        [DllImport("msi.dll")]
        static extern int MsiSetInternalUI(int level, IntPtr owner);
        [UnmanagedFunctionPointer(CallingConvention.Winapi, CharSet=CharSet.Unicode)]
        delegate int InstallerUI(IntPtr context, uint type, string message);
        [DllImport("msi.dll", CharSet=CharSet.Unicode)]
        static extern IntPtr MsiSetExternalUI(InstallerUI handler, uint mask, IntPtr context);

        static string Property(string id, string key)
        {
            int size = 1024;
            var value = new StringBuilder(size);
            int result = MsiGetProductInfo(id, key, value, ref size);
            if (result != 0) throw new Win32Exception(result);
            return value.ToString();
        }

        internal static Operation Detect()
        {
            var code = new StringBuilder(39);
            int result = MsiEnumRelatedProducts(Build.Family, 0, 0, code);
            if (result == 259) return Operation.Install; // ERROR_NO_MORE_ITEMS
            if (result != 0) throw new Win32Exception(result);
            string id = code.ToString();
            if (MsiEnumRelatedProducts(Build.Family, 0, 1, code) != 259 ||
                !String.Equals(Property(id, "InstallLocation").TrimEnd('\\'), Root, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Manage your existing copy of Aorta in Windows Settings under Installed apps.");
            if (id == Build.Product) return Operation.Repair;
            if (new Version(Property(id, "VersionString")) < new Version(Build.Version)) return Operation.Update;
            throw new InvalidOperationException("This account already has a different build of this version or a newer one. Use its original installer to repair it.");
        }

        internal static Stream Resource(string name)
        {
            return Assembly.GetExecutingAssembly().GetManifestResourceStream(name)
                ?? throw new InvalidDataException("Missing installer resource " + name);
        }

        internal static void Verify(Stream stream)
        {
            using (var sha = SHA256.Create()) {
                if (BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "") != Build.Sha256)
                    throw new InvalidDataException("The embedded package is damaged. Download a fresh copy of Aorta Setup.");
            }
        }

        static void CheckDestination(Operation action, bool desktop)
        {
            var state = Detect();
            if (state != (action == Operation.Remove ? Operation.Repair : action))
                throw new InvalidOperationException("The installation changed. Close setup and open it again.");
            if (Directory.Exists(Root) && ((File.GetAttributes(Root) & FileAttributes.ReparsePoint) != 0 ||
                action == Operation.Install && Directory.EnumerateFileSystemEntries(Root).Any()))
                throw new InvalidOperationException("The Aorta folder already contains files or links. Move them to a safe location before installing.");
            if (action == Operation.Install) {
                var links = new[] { Environment.SpecialFolder.Programs, Environment.SpecialFolder.DesktopDirectory };
                foreach (var place in links) {
                    if (place == Environment.SpecialFolder.DesktopDirectory && !desktop) continue;
                    var link = Path.Combine(Environment.GetFolderPath(place), "Aorta.lnk");
                    if (File.Exists(link))
                        throw new InvalidOperationException("A shortcut already exists at " + link + ". Rename it before installing.");
                }
            }
            int session;
            using (var current = Process.GetCurrentProcess()) session = current.SessionId;
            foreach (var process in Process.GetProcessesByName("aorta")) {
                using (process) {
                    if (process.SessionId == session)
                        throw new InvalidOperationException("Save your work and close Aorta before continuing.");
                }
            }
        }

        internal static bool Run(Operation action, bool desktop, Action<string> status)
        {
            CheckDestination(action, desktop);
            string properties = "REBOOT=ReallySuppress MSIRESTARTMANAGERCONTROL=Disable";
            if (action == Operation.Remove) properties += " REMOVE=ALL";
            if (action == Operation.Repair) properties += " REINSTALL=ALL REINSTALLMODE=amus";
            if (action == Operation.Install && desktop) properties += " DESKTOPSHORTCUT=1";

            string temp = Path.Combine(Path.GetTempPath(), "Aorta-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temp);
            string file = Path.Combine(temp, "Aorta.msi");
            try {
                using (var output = new FileStream(file, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                    using (var input = Resource("Aorta.msi")) input.CopyTo(output);
                }
                using (var locked = File.Open(file, FileMode.Open, FileAccess.Read, FileShare.Read)) {
                    Verify(locked);
                    status("Preparing Windows Installer");
                    InstallerUI handler = (ctx, type, message) => {
                        if ((type >> 24) == 8 && message != null) {
                            if (message.Contains("InstallFiles")) status("Copying editor files");
                            else if (message.Contains("CreateShortcuts")) status("Creating shortcuts");
                            else if (message.Contains("RemoveFiles")) status("Removing program files");
                            else if (message.Contains("InstallFinalize")) status("Finishing up");
                        }
                        return 0;
                    };
                    int previous = MsiSetInternalUI(2, IntPtr.Zero);
                    if (previous == 0) throw new InvalidOperationException("Windows Installer is unavailable.");
                    MsiSetExternalUI(handler, 1u << 8, IntPtr.Zero);
                    int result;
                    try { result = MsiInstallProduct(file, properties); }
                    finally {
                        MsiSetExternalUI(null, 0, IntPtr.Zero);
                        MsiSetInternalUI(previous, IntPtr.Zero);
                        GC.KeepAlive(handler);
                    }
                    if (result == 3010) return true;
                    if (result != 0) throw new Win32Exception(result,
                        new Win32Exception(result).Message + " (Windows Installer " + result + ")");
                    return false;
                }
            } finally {
                try { File.Delete(file); Directory.Delete(temp); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }
}
