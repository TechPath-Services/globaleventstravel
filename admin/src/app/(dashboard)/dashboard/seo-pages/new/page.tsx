"use client";

import { PageHeader } from "@/components/layout/PageHeader";
import { SeoPageForm } from "@/components/forms/SeoPageForm";

export default function NewSeoPage() {
  return (
    <div>
      <PageHeader
        title="New Dynamic SEO Page"
        description="Configure dynamic trek filters, FAQs, and SEO metadata for a root-level landing page."
        breadcrumbs={[
          { label: "Content" },
          { label: "SEO Pages", href: "/dashboard/seo-pages" },
          { label: "New" },
        ]}
      />
      <SeoPageForm />
    </div>
  );
}
