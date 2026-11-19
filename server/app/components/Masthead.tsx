import Image from "next/image";

// The white band with the two logos, shared by the dashboard and the login page.
export function Masthead() {
  return (
    <header className="masthead">
      <div className="masthead-inner">
        <Image
          src="/logos/fontys.webp"
          alt="Fontys"
          width={88}
          height={48}
          className="logo logo-fontys"
        />
        <Image
          src="/logos/interreg.png"
          alt="Interreg, European Union"
          width={205}
          height={56}
          className="logo logo-interreg"
        />
      </div>
    </header>
  );
}
